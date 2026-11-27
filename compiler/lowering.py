"""AST lowering: rewrite Python into the shapes Scratch blocks can express.

The backend (sb3_compiler.py) only has to handle "Scratch-shaped" Python:
straight-line statements, if/else, while/for-range loops without break or
continue, and calls whose values are already in variables. Everything else is
rewritten here:

* Function-local variables are renamed to ``func.name`` so callers and callees
  stop clobbering each other's loop counters.
* Calls to user functions inside expressions are hoisted into a statement plus a
  read of ``func.return``.
* ``a if c else b``, ``min``/``max``, tuple swaps, ``for x in list``,
  ``enumerate``, ``del lst[i]`` and ``while <cond with calls>`` are expanded.
* ``break``/``continue`` become flag variables plus guards.
* Recursive functions save their locals on a per-function stack list around
  recursive calls, so recursion behaves like Python.
"""

import ast
import copy
from typing import Dict, List, Optional, Set, Tuple

from .errors import CompileError

# Functions whose first argument names a variable/list as a *string*. Names used
# this way must keep their real (unprefixed) name.
_NAME_REF_CALLS = {"show_variable", "hide_variable", "show_list", "hide_list", "list_length",
                   "list_item", "list_contains", "list_item_index"}
_MODULE_NAMES = {"math", "random"}


_ARG_ID_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


class ProcInfo:
    """A user function compiled to a Scratch custom block."""

    def __init__(self, node: ast.FunctionDef, proccode: Optional[str] = None, warp: Optional[bool] = None,
                 explicit: bool = False):
        self.node = node
        self.name = node.name
        self.params = [a.arg for a in node.args.args]
        defaults = node.args.defaults
        self.defaults: List[Optional[ast.expr]] = [None] * (len(self.params) - len(defaults)) + list(defaults)
        self.param_types = []
        for a in node.args.args:
            ann = a.annotation
            is_bool = isinstance(ann, ast.Name) and ann.id == "bool"
            self.param_types.append("boolean" if is_bool else "string_number")
        self.param_str = {a.arg for a in node.args.args if isinstance(a.annotation, ast.Name) and a.annotation.id == "str"}
        self.returns = any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(node))
        self.explicit = explicit
        if proccode is None:
            proccode = " ".join([node.name] + ["%b" if t == "boolean" else "%s" for t in self.param_types])
        self.proccode = proccode
        self.warp = warp  # None = decide automatically
        self.prefix = node.name
        self.ret_var = f"{node.name}.return"
        # Short argument ids (they are only input keys; the editor shows argumentnames).
        # Letters only: integer-like keys would be reordered by JavaScript objects.
        self.arg_ids = [_ARG_ID_CHARS[i] if i < len(_ARG_ID_CHARS) else f"a{i}" for i in range(len(self.params))]
        self.reporter_params: Set[str] = set(self.params)  # params read via argument reporters
        self.lowered: List[ast.stmt] = []


def _set_loc(new_nodes, old: ast.AST):
    """Give synthetic nodes the location of the statement they came from."""
    items = new_nodes if isinstance(new_nodes, list) else [new_nodes]
    for item in items:
        for sub in ast.walk(item):
            if getattr(sub, "lineno", None) is None and hasattr(old, "lineno"):
                sub.lineno = old.lineno
                sub.col_offset = getattr(old, "col_offset", 0)
                sub.end_lineno = getattr(old, "end_lineno", old.lineno)
                sub.end_col_offset = getattr(old, "end_col_offset", 0)
            if not hasattr(sub, "_scratchpy_file") and hasattr(old, "_scratchpy_file"):
                sub._scratchpy_file = old._scratchpy_file
    return new_nodes


def _name(id_: str, store: bool = False) -> ast.Name:
    return ast.Name(id=id_, ctx=ast.Store() if store else ast.Load())


def _num(v) -> ast.Constant:
    return ast.Constant(value=v)


def _assign(target: str, value: ast.expr) -> ast.Assign:
    return ast.Assign(targets=[_name(target, True)], value=value, lineno=None)


def _eq(name: str, value) -> ast.Compare:
    return ast.Compare(left=_name(name), ops=[ast.Eq()], comparators=[_num(value)])


def _is_simple(expr: ast.expr) -> bool:
    if isinstance(expr, (ast.Constant, ast.Name)):
        return True
    if isinstance(expr, ast.UnaryOp) and isinstance(expr.operand, ast.Constant):
        return True
    return False


# ---------------------------------------------------------------------------
# Name analysis
# ---------------------------------------------------------------------------

class NameUse(ast.NodeVisitor):
    """Collect variable names (not function names) used in a function body."""

    def __init__(self):
        self.loaded: Set[str] = set()
        self.stored: Set[str] = set()
        self.for_targets: Set[str] = set()
        self.declared_global: Set[str] = set()
        self.string_refs: Set[str] = set()

    def visit_Call(self, node: ast.Call):
        if isinstance(node.func, ast.Name):
            if node.func.id in _NAME_REF_CALLS and node.args and isinstance(node.args[0], ast.Constant):
                self.string_refs.add(str(node.args[0].value))
            if node.func.id == "of" and node.args and isinstance(node.args[0], ast.Constant):
                self.string_refs.add(str(node.args[0].value))
        else:
            self.visit(node.func)
        for a in node.args:
            self.visit(a)
        for k in node.keywords:
            self.visit(k.value)

    def visit_Attribute(self, node: ast.Attribute):
        if isinstance(node.value, ast.Name) and node.value.id in _MODULE_NAMES:
            return
        self.visit(node.value)

    def visit_Name(self, node: ast.Name):
        if isinstance(node.ctx, ast.Store):
            self.stored.add(node.id)
        else:
            self.loaded.add(node.id)

    def visit_For(self, node: ast.For):
        for t in ast.walk(node.target):
            if isinstance(t, ast.Name):
                self.for_targets.add(t.id)
        self.generic_visit(node)

    def visit_Global(self, node: ast.Global):
        self.declared_global.update(node.names)

    visit_Nonlocal = visit_Global

    def visit_FunctionDef(self, node: ast.FunctionDef):
        for stmt in node.body:
            self.visit(stmt)

    @property
    def all(self) -> Set[str]:
        return self.loaded | self.stored


def names_in(nodes) -> NameUse:
    v = NameUse()
    for n in (nodes if isinstance(nodes, list) else [nodes]):
        v.visit(n)
    return v


class Renamer(ast.NodeTransformer):
    def __init__(self, mapping: Dict[str, str]):
        self.mapping = mapping

    def visit_Name(self, node: ast.Name):
        if node.id in self.mapping:
            return ast.copy_location(ast.Name(id=self.mapping[node.id], ctx=node.ctx), node)
        return node

    def visit_Call(self, node: ast.Call):
        # Function names are not variables.
        if not isinstance(node.func, ast.Name):
            node.func = self.visit(node.func)
        node.args = [self.visit(a) for a in node.args]
        for k in node.keywords:
            k.value = self.visit(k.value)
        return node


def localize(fn: ast.FunctionDef, prefix: str, is_proc: bool, protected: Set[str],
             counts: Dict[str, int], proc: Optional[ProcInfo], python_scoping: bool = False,
             warnings: Optional[List[Tuple[str, ast.AST]]] = None,
             shared_uses: Optional[Set[str]] = None) -> List[ast.stmt]:
    """Return a renamed deep copy of fn.body with function-local names prefixed.

    Plain `def` procedures follow Python (`python_scoping`): every name assigned
    in the function is local unless declared `global` (or protected: stage
    globals, UPPER_CASE constants, names referenced by string).
    Event scripts and legacy @custom_block functions use the older DSL rule: a
    name is local when it is a for-loop target, or (procedures) when it is used
    nowhere else in the sprite.
    Parameters that are reassigned are copied into a local at entry.
    """
    body = copy.deepcopy(fn.body)
    use = names_in(body)
    blocked = protected | use.declared_global
    params = set(proc.params) if proc else set()
    mapping: Dict[str, str] = {}
    # Lists are sprite-level objects in Scratch. `items = []` inside a setup function
    # that other functions use is the shared list (in CPython that code would raise
    # NameError anyway, so no valid program changes meaning).
    list_assigned: Set[str] = set()
    for n in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            v = n.value
            if isinstance(v, (ast.List, ast.ListComp)) or (
                    isinstance(v, ast.BinOp) and isinstance(v.op, ast.Mult)
                    and (isinstance(v.left, ast.List) or isinstance(v.right, ast.List))):
                list_assigned.add(n.targets[0].id)
    for name in use.all:
        if name in blocked or name in params:
            continue
        if python_scoping and name in list_assigned and counts.get(name, 0) > 1:
            continue
        if python_scoping and name in use.stored:
            mapping[name] = f"{prefix}.{name}"
            if warnings is not None and shared_uses is not None and name in shared_uses \
                    and name not in use.for_targets:
                warnings.append((name, fn))
        elif name in use.for_targets or (is_proc and not python_scoping and counts.get(name, 0) <= 1):
            mapping[name] = f"{prefix}.{name}"
    entry: List[ast.stmt] = []
    if proc:
        for p in proc.params:
            if p in use.stored:
                mapping[p] = f"{prefix}.{p}"
                entry.append(_set_loc(_assign(mapping[p], _name(p)), fn))
        proc.reporter_params = {p for p in proc.params if p not in mapping}
    renamed = [Renamer(mapping).visit(stmt) for stmt in body]
    return entry + renamed


# ---------------------------------------------------------------------------
# Statement lowering
# ---------------------------------------------------------------------------

class Lowerer:
    def __init__(self, prefix: str, procs: Dict[str, ProcInfo], list_names: Set[str],
                 proc: Optional[ProcInfo] = None, filename: Optional[str] = None):
        self.prefix = prefix
        self.procs = procs
        self.list_names = list_names
        self.proc = proc
        self.filename = filename
        self.counter = 0
        self.string_names: Set[str] = set()  # from `x: str = ...`

    def fresh(self, kind: str) -> str:
        self.counter += 1
        return f"{self.prefix}._{kind}{self.counter}"

    def error(self, message: str, node: ast.AST) -> CompileError:
        return CompileError(message, node, self.filename or getattr(node, "_scratchpy_file", None))

    # -- expressions ------------------------------------------------------

    def hoist(self, expr: ast.expr) -> Tuple[List[ast.stmt], ast.expr]:
        if expr is None:
            return [], expr
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id in self.procs:
            pre, call = self.hoist_call_args(expr)
            info = self.procs[expr.func.id]
            if not info.returns:
                raise self.error(f"{info.name}() does not return a value, so it can't be used in an expression", expr)
            tmp = self.fresh("t")
            pre += _set_loc([ast.Expr(value=call), _assign(tmp, _name(info.ret_var))], expr)
            return pre, _name(tmp)

        if isinstance(expr, ast.BoolOp) and any(self._calls_proc(v) for v in expr.values[1:]):
            # Short-circuit: later operands that call functions run only when needed.
            # Pure operands stay a plain operator_and/or (both sides are evaluated,
            # which is harmless without side effects).
            tmp = self.fresh("t")
            is_and = isinstance(expr.op, ast.And)
            done = _assign(tmp, _num(1 if is_and else 0))
            fail = _num(0 if is_and else 1)
            inner: List[ast.stmt] = [done]
            for v in reversed(expr.values):
                p, nv = self.hoist(v)
                test = nv if is_and else ast.UnaryOp(op=ast.Not(), operand=nv)
                inner = p + [_set_loc(ast.If(test=test, body=inner, orelse=[]), expr)]
            pre = [_set_loc(_assign(tmp, fail), expr)] + inner
            return pre, _set_loc(ast.Compare(left=_name(tmp), ops=[ast.Eq()], comparators=[_num(1)]), expr)

        if isinstance(expr, ast.IfExp):
            pre, test = self.hoist(expr.test)
            tmp = self.fresh("t")
            body = self.lower_stmt(_set_loc(_assign(tmp, expr.body), expr))
            orelse = self.lower_stmt(_set_loc(_assign(tmp, expr.orelse), expr))
            pre.append(_set_loc(ast.If(test=test, body=body, orelse=orelse), expr))
            return pre, _name(tmp)

        if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id in ("min", "max")
                and not expr.keywords and len(expr.args) >= 2):
            pre: List[ast.stmt] = []
            values = []
            for a in expr.args:
                p, v = self.hoist(a)
                pre += p
                if not _is_simple(v):
                    t = self.fresh("t")
                    pre.append(_set_loc(_assign(t, v), expr))
                    v = _name(t)
                values.append(v)
            tmp = self.fresh("t")
            pre.append(_set_loc(_assign(tmp, values[0]), expr))
            op = ast.Lt() if expr.func.id == "min" else ast.Gt()
            for v in values[1:]:
                pre.append(_set_loc(ast.If(test=ast.Compare(left=v, ops=[op], comparators=[_name(tmp)]),
                                           body=[_assign(tmp, v)], orelse=[]), expr))
            return pre, _name(tmp)

        is_atan2 = (isinstance(expr, ast.Call) and len(expr.args) == 2 and not expr.keywords and (
            (isinstance(expr.func, ast.Name) and expr.func.id == "atan2d") or
            (isinstance(expr.func, ast.Attribute) and isinstance(expr.func.value, ast.Name)
             and expr.func.value.id == "math" and expr.func.attr == "atan2")))
        if is_atan2:
            # atan2 via Scratch's atan (degrees) plus quadrant fix-ups.
            pre: List[ast.stmt] = []
            ys, xs = [], []
            for a, bucket in ((expr.args[0], ys), (expr.args[1], xs)):
                p, v = self.hoist(a)
                pre += p
                t = self.fresh("t")
                pre.append(_set_loc(_assign(t, v), expr))
                bucket.append(_name(t))
            y, x = ys[0], xs[0]
            out = self.fresh("t")
            atan = ast.Call(func=_name("atand"), args=[ast.BinOp(left=y, op=ast.Div(), right=x)], keywords=[])
            def cmp(a, op, b):
                return ast.Compare(left=a, ops=[op], comparators=[b])
            zero_x = ast.If(test=cmp(y, ast.Gt(), _num(0)), body=[_assign(out, _num(90))], orelse=[
                ast.If(test=cmp(y, ast.Lt(), _num(0)), body=[_assign(out, _num(-90))], orelse=[_assign(out, _num(0))])])
            neg_x = ast.If(test=cmp(x, ast.Lt(), _num(0)), body=[
                ast.If(test=cmp(y, ast.Lt(), _num(0)),
                       body=[ast.AugAssign(target=_name(out, True), op=ast.Sub(), value=_num(180))],
                       orelse=[ast.AugAssign(target=_name(out, True), op=ast.Add(), value=_num(180))])], orelse=[])
            pre.append(_set_loc(ast.If(test=cmp(x, ast.Eq(), _num(0)), body=[zero_x],
                                       orelse=[_assign(out, atan), neg_x]), expr))
            if isinstance(expr.func, ast.Attribute):  # math.atan2 -> radians
                return pre, ast.BinOp(left=_name(out), op=ast.Div(), right=_num(57.29577951308232))
            return pre, _name(out)

        if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id == "int"
                and len(expr.args) == 1 and not _is_simple(expr.args[0])):
            pre, v = self.hoist(expr.args[0])
            tmp = self.fresh("t")
            pre.append(_set_loc(_assign(tmp, v), expr))
            return pre, ast.copy_location(ast.Call(func=expr.func, args=[_name(tmp)], keywords=[]), expr)

        if isinstance(expr, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
                             ast.Dict, ast.Set, ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr)):
            # Left for the backend / consteval to accept or reject with a clear message.
            return [], expr

        pre: List[ast.stmt] = []
        for field, value in ast.iter_fields(expr):
            if isinstance(value, ast.expr):
                p, nv = self.hoist(value)
                pre += p
                setattr(expr, field, nv)
            elif isinstance(value, list):
                new_list = []
                for item in value:
                    if isinstance(item, ast.expr):
                        p, nv = self.hoist(item)
                        pre += p
                        new_list.append(nv)
                    elif isinstance(item, ast.keyword):
                        p, nv = self.hoist(item.value)
                        pre += p
                        item.value = nv
                        new_list.append(item)
                    else:
                        new_list.append(item)
                setattr(expr, field, new_list)
        return pre, expr

    def _calls_proc(self, expr: ast.expr) -> bool:
        return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in self.procs
                   for n in ast.walk(expr))

    def hoist_call_args(self, call: ast.Call) -> Tuple[List[ast.stmt], ast.Call]:
        pre: List[ast.stmt] = []
        args = []
        for a in call.args:
            p, v = self.hoist(a)
            pre += p
            args.append(v)
        keywords = []
        for k in call.keywords:
            p, v = self.hoist(k.value)
            pre += p
            keywords.append(ast.keyword(arg=k.arg, value=v))
        new_call = ast.copy_location(ast.Call(func=call.func, args=args, keywords=keywords), call)
        return pre, new_call

    # -- statements -------------------------------------------------------

    def lower_block(self, stmts: List[ast.stmt]) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        for s in stmts:
            try:
                out.extend(self.lower_stmt(s))
            except CompileError as e:
                raise e.attach(s, self.filename)
        return out

    def lower_stmt(self, s: ast.stmt) -> List[ast.stmt]:
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant):
                return []  # docstring / bare literal
            if isinstance(s.value, ast.Call):
                pre, call = self.hoist_call_args(s.value)
                return pre + [_set_loc(ast.Expr(value=call), s)]
            raise self.error("only function calls can be used as statements", s)

        if isinstance(s, ast.Assign):
            return self.lower_assign(s)

        if isinstance(s, ast.AnnAssign):
            if isinstance(s.target, ast.Name) and isinstance(s.annotation, ast.Name) and s.annotation.id == "str":
                self.string_names.add(s.target.id)
            if s.value is None:
                return []
            return self.lower_assign(_set_loc(ast.Assign(targets=[s.target], value=s.value), s))

        if isinstance(s, ast.AugAssign):
            pre, value = self.hoist(s.value)
            if isinstance(s.target, ast.Name):
                return pre + [_set_loc(ast.AugAssign(target=s.target, op=s.op, value=value), s)]
            if isinstance(s.target, ast.Subscript):
                p2, index = self.hoist(s.target.slice)
                pre += p2
                if not _is_simple(index):
                    t = self.fresh("t")
                    pre.append(_set_loc(_assign(t, index), s))
                    index = _name(t)
                load = ast.Subscript(value=s.target.value, slice=index, ctx=ast.Load())
                store = ast.Subscript(value=s.target.value, slice=index, ctx=ast.Store())
                new = ast.Assign(targets=[store], value=ast.BinOp(left=load, op=s.op, right=value))
                return pre + [_set_loc(new, s)]
            raise self.error("augmented assignment only supports variables and list items", s)

        if isinstance(s, ast.If):
            pre, test = self.hoist(s.test)
            node = ast.If(test=test, body=self.lower_block(s.body), orelse=self.lower_block(s.orelse))
            return pre + [_set_loc(ast.copy_location(node, s), s)]

        if isinstance(s, ast.While):
            if s.orelse:
                raise self.error("while/else is not supported", s)
            pre, test = self.hoist(s.test)
            body = self.lower_block(s.body)
            if pre:
                guard = ast.If(test=ast.UnaryOp(op=ast.Not(), operand=test), body=[ast.Break()], orelse=[])
                node = ast.While(test=_num(True), body=pre + [guard] + body, orelse=[])
            else:
                node = ast.While(test=test, body=body, orelse=[])
            return [_set_loc(ast.copy_location(node, s), s)]

        if isinstance(s, ast.For):
            return self.lower_for(s)

        if isinstance(s, ast.Return):
            if s.value is None:
                return [_set_loc(ast.Return(value=None), s)]
            if self.proc is None:
                raise self.error("return with a value is only allowed inside a function", s)
            value = s.value
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in self.procs:
                pre, call = self.hoist_call_args(value)
                callee = self.procs[value.func.id]
                if not callee.returns:
                    raise self.error(f"{callee.name}() does not return a value", s)
                out = pre + [ast.Expr(value=call), _assign(self.proc.ret_var, _name(callee.ret_var)), ast.Return(value=None)]
                return _set_loc(out, s)
            pre, v = self.hoist(value)
            return pre + _set_loc([_assign(self.proc.ret_var, v), ast.Return(value=None)], s)

        if isinstance(s, (ast.Break, ast.Continue, ast.Pass)):
            return [s]

        if isinstance(s, (ast.Global, ast.Nonlocal)):
            return []

        if isinstance(s, ast.Delete):
            out = []
            for t in s.targets:
                if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                    call = ast.Call(func=ast.Attribute(value=t.value, attr="pop", ctx=ast.Load()), args=[t.slice], keywords=[])
                    out += self.lower_stmt(_set_loc(ast.Expr(value=call), s))
                else:
                    raise self.error("del only supports list items: del items[i]", s)
            return out

        if isinstance(s, ast.FunctionDef):
            raise self.error("nested functions are not supported; define it at sprite or module level", s)
        if isinstance(s, (ast.Try, ast.Raise, ast.With, ast.ClassDef, ast.Import, ast.ImportFrom,
                          ast.AsyncFunctionDef, ast.AsyncFor, ast.AsyncWith, ast.Assert)):
            raise self.error(f"{type(s).__name__.lower()} statements are not supported in Scratch", s)
        if hasattr(ast, "Match") and isinstance(s, ast.Match):
            raise self.error("match statements are not supported; use if/elif", s)
        raise self.error(f"statement type {type(s).__name__} is not supported", s)

    def lower_assign(self, s: ast.Assign) -> List[ast.stmt]:
        if len(s.targets) > 1:
            first = self.lower_assign(_set_loc(ast.Assign(targets=[s.targets[0]], value=s.value), s))
            if not isinstance(s.targets[0], ast.Name):
                raise self.error("chained assignment needs a plain variable as its first target", s)
            rest = []
            for t in s.targets[1:]:
                rest += self.lower_assign(_set_loc(ast.Assign(targets=[t], value=_name(s.targets[0].id)), s))
            return first + rest

        target = s.targets[0]
        if isinstance(target, (ast.Tuple, ast.List)):
            if not isinstance(s.value, (ast.Tuple, ast.List)) or len(s.value.elts) != len(target.elts):
                raise self.error("tuple assignment needs a tuple of the same length on the right, e.g. a, b = b, a", s)
            pre: List[ast.stmt] = []
            temps = []
            for v in s.value.elts:
                p, nv = self.hoist(v)
                pre += p
                if _is_simple(nv) and not isinstance(nv, ast.Name):
                    temps.append(nv)
                else:
                    t = self.fresh("t")
                    pre.append(_set_loc(_assign(t, nv), s))
                    temps.append(_name(t))
            for tgt, val in zip(target.elts, temps):
                pre += self.lower_assign(_set_loc(ast.Assign(targets=[tgt], value=val), s))
            return pre

        value = s.value
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in self.procs:
            pre, call = self.hoist_call_args(value)
            callee = self.procs[value.func.id]
            if not callee.returns:
                raise self.error(f"{callee.name}() does not return a value", s)
            pre.append(_set_loc(ast.Expr(value=call), s))
            p2, target = self.hoist_target(target)
            return pre + p2 + [_set_loc(ast.Assign(targets=[target], value=_name(callee.ret_var)), s)]

        if isinstance(value, ast.List) and isinstance(target, ast.Name):
            # Keep list literals intact for the backend (data lists / bulk init),
            # but hoist anything inside the elements.
            pre: List[ast.stmt] = []
            elts = []
            for e in value.elts:
                p, ne = self.hoist(e)
                pre += p
                elts.append(ne)
            value.elts = elts
            return pre + [s]

        pre, value = self.hoist(value)
        p2, target = self.hoist_target(target)
        return pre + p2 + [_set_loc(ast.copy_location(ast.Assign(targets=[target], value=value), s), s)]

    def hoist_target(self, target: ast.expr) -> Tuple[List[ast.stmt], ast.expr]:
        if isinstance(target, ast.Subscript):
            pre, index = self.hoist(target.slice)
            return pre, ast.copy_location(ast.Subscript(value=target.value, slice=index, ctx=ast.Store()), target)
        return [], target

    def lower_for(self, s: ast.For) -> List[ast.stmt]:
        if s.orelse:
            raise self.error("for/else is not supported", s)
        it = s.iter

        def index_loop(seq: ast.expr, index_name: Optional[str], item_target: Optional[ast.expr]) -> List[ast.stmt]:
            pre: List[ast.stmt] = []
            if not isinstance(seq, ast.Name):
                p, seq_v = self.hoist(seq)
                pre += p
                if isinstance(seq_v, ast.List):
                    tmp_list = self.fresh("l")
                    self.list_names.add(tmp_list)
                    pre.append(_set_loc(ast.Assign(targets=[_name(tmp_list, True)], value=seq_v), s))
                    seq = _name(tmp_list)
                elif _is_simple(seq_v):
                    seq = seq_v
                else:
                    t = self.fresh("t")
                    pre.append(_set_loc(_assign(t, seq_v), s))
                    seq = _name(t)
            idx = index_name or self.fresh("i")
            body = []
            if item_target is not None:
                body.append(_set_loc(ast.Assign(targets=[item_target],
                                                value=ast.Subscript(value=seq, slice=_name(idx), ctx=ast.Load())), s))
            body += s.body
            loop = ast.For(target=_name(idx, True),
                           iter=ast.Call(func=_name("range"), args=[ast.Call(func=_name("len"), args=[seq], keywords=[])], keywords=[]),
                           body=body, orelse=[])
            return pre + self.lower_for(_set_loc(ast.copy_location(loop, s), s))

        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range":
            if not isinstance(s.target, ast.Name):
                raise self.error("for loops over range() need a single loop variable", s)
            if it.keywords or not 1 <= len(it.args) <= 3:
                raise self.error("range() takes 1 to 3 positional arguments", it)
            pre: List[ast.stmt] = []
            args = []
            for a in it.args:
                p, v = self.hoist(a)
                pre += p
                args.append(v)
            var = s.target.id
            body = s.body
            target = s.target
            if var in names_in(body).stored:
                # Python ignores reassignment of the loop variable; iterate a hidden counter.
                hidden = self.fresh("k")
                body = [_set_loc(_assign(var, _name(hidden)), s)] + body
                target = _name(hidden, True)
            new_iter = ast.copy_location(ast.Call(func=it.func, args=args, keywords=[]), it)
            node = ast.For(target=target, iter=new_iter, body=self.lower_block(body), orelse=[])
            return pre + [_set_loc(ast.copy_location(node, s), s)]

        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "enumerate":
            if not (isinstance(s.target, ast.Tuple) and len(s.target.elts) == 2 and isinstance(s.target.elts[0], ast.Name)):
                raise self.error("use `for i, item in enumerate(items):`", s)
            if len(it.args) != 1 or it.keywords:
                raise self.error("enumerate() start= is not supported", it)
            return index_loop(it.args[0], s.target.elts[0].id, s.target.elts[1])

        if isinstance(it, (ast.Name, ast.List, ast.Constant, ast.Subscript, ast.Call, ast.BinOp, ast.JoinedStr)):
            return index_loop(it, None, s.target)

        raise self.error("for loops support range(), lists, strings and enumerate()", s)

    # -- break / continue -------------------------------------------------

    def lower_loops(self, stmts: List[ast.stmt], in_loop: bool = False) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        for s in stmts:
            if isinstance(s, (ast.While, ast.For)):
                body = self.lower_loops(s.body, True)
                has_b = _contains_jump(body, ast.Break)
                has_c = _contains_jump(body, ast.Continue)
                if not (has_b or has_c):
                    s.body = body
                    out.append(s)
                else:
                    out.extend(_set_loc(self.rewrite_loop(s, body, has_b, has_c), s))
            elif isinstance(s, ast.If):
                s.body = self.lower_loops(s.body, in_loop)
                s.orelse = self.lower_loops(s.orelse, in_loop)
                out.append(s)
            else:
                if isinstance(s, (ast.Break, ast.Continue)) and not in_loop:
                    raise self.error(f"'{type(s).__name__.lower()}' outside a loop", s)
                out.append(s)
        return out

    def rewrite_loop(self, s, body, has_b: bool, has_c: bool) -> List[ast.stmt]:
        brk = self.fresh("brk") if has_b else None
        cont = self.fresh("cont") if has_c else None
        guard_terms = []
        if brk:
            guard_terms.append(_eq(brk, 0))
        if cont:
            guard_terms.append(_eq(cont, 0))
        guard_test = guard_terms[0] if len(guard_terms) == 1 else ast.BoolOp(op=ast.And(), values=guard_terms)
        guarded = _guard(body, brk, cont, guard_test)
        pre: List[ast.stmt] = [_assign(brk, _num(0))] if brk else []
        reset = [_assign(cont, _num(0))] if cont else []

        if isinstance(s, ast.While):
            infinite = isinstance(s.test, ast.Constant) and s.test.value is True
            if brk:
                test = _eq(brk, 0) if infinite else ast.BoolOp(op=ast.And(), values=[_eq(brk, 0), s.test])
            else:
                test = s.test
            return pre + [ast.While(test=test, body=reset + guarded, orelse=[])]

        # for-range
        args = s.iter.args
        start, stop, step = (_num(0), args[0], _num(1)) if len(args) == 1 else (args[0], args[1], args[2] if len(args) == 3 else _num(1))
        step_value = _const_number(step)
        if step_value is None:
            raise self.error("a for loop with break/continue needs a constant range() step", s)
        if step_value == 0:
            raise self.error("range() step cannot be 0", s)
        var = s.target.id
        cmp = ast.Lt() if step_value > 0 else ast.Gt()
        in_range = ast.Compare(left=_name(var), ops=[cmp], comparators=[stop])
        test = ast.BoolOp(op=ast.And(), values=[_eq(brk, 0), in_range]) if brk else in_range
        inc: ast.stmt = ast.AugAssign(target=_name(var, True), op=ast.Add(), value=step)
        if brk:
            inc = ast.If(test=_eq(brk, 0), body=[inc], orelse=[])
        return pre + [_assign(var, start), ast.While(test=test, body=reset + guarded + [inc], orelse=[])]


def _const_number(expr: ast.expr) -> Optional[float]:
    try:
        v = ast.literal_eval(expr)
    except (ValueError, TypeError, SyntaxError):
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v


def _contains_jump(stmts: List[ast.stmt], kind) -> bool:
    for s in stmts:
        if isinstance(s, kind):
            return True
        if isinstance(s, ast.If) and (_contains_jump(s.body, kind) or _contains_jump(s.orelse, kind)):
            return True
    return False


def _guard(stmts: List[ast.stmt], brk: Optional[str], cont: Optional[str], guard_test: ast.expr) -> List[ast.stmt]:
    out: List[ast.stmt] = []
    for k, s in enumerate(stmts):
        if isinstance(s, ast.Break):
            out.append(_set_loc(_assign(brk, _num(1)), s))
            return out
        if isinstance(s, ast.Continue):
            out.append(_set_loc(_assign(cont, _num(1)), s))
            return out
        if isinstance(s, ast.If) and (_contains_jump([s], ast.Break) or _contains_jump([s], ast.Continue)):
            s.body = _guard(s.body, brk, cont, guard_test)
            s.orelse = _guard(s.orelse, brk, cont, guard_test)
            out.append(s)
            rest = _guard(stmts[k + 1:], brk, cont, guard_test)
            if rest:
                out.append(_set_loc(ast.If(test=copy.deepcopy(guard_test), body=rest, orelse=[]), s))
            return out
        out.append(s)
    return out


# ---------------------------------------------------------------------------
# Recursion support
# ---------------------------------------------------------------------------

def call_graph(procs: Dict[str, ProcInfo]) -> Dict[str, Set[str]]:
    graph: Dict[str, Set[str]] = {}
    for name, info in procs.items():
        callees = set()
        for n in ast.walk(ast.Module(body=info.lowered or info.node.body, type_ignores=[])):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in procs:
                callees.add(n.func.id)
        graph[name] = callees
    return graph


def recursive_groups(graph: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    """Map each recursive function to the set of functions in its cycle."""
    result: Dict[str, Set[str]] = {}
    for start in graph:
        seen = set()
        stack = list(graph[start])
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            stack.extend(graph.get(n, ()))
        if start in seen:
            # members of the cycle: nodes that can reach start and are reachable from it
            cycle = {n for n in seen if start in _reach(graph, n)}
            cycle.add(start)
            result[start] = cycle
    return result


def _reach(graph, start) -> Set[str]:
    seen = set()
    stack = list(graph.get(start, ()))
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        stack.extend(graph.get(n, ()))
    return seen


def add_recursion_frames(info: ProcInfo, cycle: Set[str]) -> None:
    """Save/restore this function's locals around calls into its own cycle."""
    prefix = info.prefix + "."
    locals_: List[str] = []
    for n in ast.walk(ast.Module(body=info.lowered, type_ignores=[])):
        if isinstance(n, ast.Name) and n.id.startswith(prefix) and n.id != info.ret_var and n.id not in locals_:
            locals_.append(n.id)
    if not locals_:
        return
    stack = f"{info.prefix}._stack"

    def wrap(stmts: List[ast.stmt]) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        for s in stmts:
            if (isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name)
                    and s.value.func.id in cycle):
                push = [ast.Expr(value=ast.Call(func=ast.Attribute(value=_name(stack), attr="append", ctx=ast.Load()),
                                                args=[_name(n)], keywords=[])) for n in locals_]
                pop = []
                for n in reversed(locals_):
                    pop.append(_assign(n, ast.Subscript(value=_name(stack), slice=_num(-1), ctx=ast.Load())))
                    pop.append(ast.Expr(value=ast.Call(func=ast.Attribute(value=_name(stack), attr="pop", ctx=ast.Load()),
                                                       args=[], keywords=[])))
                out += _set_loc(push, s) + [s] + _set_loc(pop, s)
            else:
                if isinstance(s, ast.If):
                    s.body = wrap(s.body)
                    s.orelse = wrap(s.orelse)
                elif isinstance(s, (ast.While, ast.For)):
                    s.body = wrap(s.body)
                out.append(s)
        return out

    info.lowered = wrap(info.lowered)


# ---------------------------------------------------------------------------
# Peephole: drop single-use call temporaries
# ---------------------------------------------------------------------------

def fold_call_temps(body: List[ast.stmt], prefix: str) -> List[ast.stmt]:
    """`f(); _t1 = f.return; x = _t1 + 1`  ->  `f(); x = f.return + 1`.

    Only when the temporary is written once, read once, and the read is in the
    *head* of the very next statement (assignment value, call arguments, `if`
    test), so no other call can run in between and clobber `f.return`."""
    tmp_prefix = f"{prefix}._t"
    reads: Dict[str, int] = {}
    writes: Dict[str, int] = {}
    for n in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(n, ast.Name) and n.id.startswith(tmp_prefix):
            d = writes if isinstance(n.ctx, ast.Store) else reads
            d[n.id] = d.get(n.id, 0) + 1

    def heads(stmt: ast.stmt) -> List[ast.expr]:
        if isinstance(stmt, ast.Assign):
            out = [stmt.value]
            for t in stmt.targets:
                if isinstance(t, ast.Subscript):
                    out.append(t.slice)
            return out
        if isinstance(stmt, ast.AugAssign):
            return [stmt.value]
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            return list(stmt.value.args) + [k.value for k in stmt.value.keywords]
        if isinstance(stmt, ast.If):
            return [stmt.test]
        return []

    def visit(stmts: List[ast.stmt]) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        i = 0
        while i < len(stmts):
            s = stmts[i]
            for field in ("body", "orelse"):
                if isinstance(getattr(s, field, None), list) and getattr(s, field):
                    setattr(s, field, visit(getattr(s, field)))
            if (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
                    and s.targets[0].id.startswith(tmp_prefix) and isinstance(s.value, ast.Name)
                    and s.value.id.endswith(".return") and i + 1 < len(stmts)):
                tmp = s.targets[0].id
                nxt = stmts[i + 1]
                if writes.get(tmp) == 1 and reads.get(tmp) == 1:
                    found = [h for h in heads(nxt)
                             if any(isinstance(n, ast.Name) and n.id == tmp for n in ast.walk(h))]
                    if found:
                        Renamer({tmp: s.value.id}).visit(nxt)
                        i += 1
                        continue
            out.append(s)
            i += 1
        return out

    return visit(body)
