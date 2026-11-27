"""Compile-time evaluation of constant expressions.

Anything this module can evaluate is computed by the compiler, not by Scratch:
`[0] * 256`, `[math.sin(i / 10) for i in range(64)]`, `texture("brick.png")`.
Lists produced this way are stored as list *contents* in project.json, so a
4096-pixel texture costs zero blocks.
"""

import ast
import math
from typing import Any, Callable, Dict, Optional, Tuple

from .assets import AssetStore, image_to_colors, rgb_int
from .errors import CompileError

_ALLOWED_NODES = (
    ast.Expression, ast.Constant, ast.List, ast.Tuple, ast.BinOp, ast.UnaryOp, ast.BoolOp,
    ast.Compare, ast.IfExp, ast.ListComp, ast.GeneratorExp, ast.comprehension, ast.Name, ast.Load, ast.Store,
    ast.Call, ast.Attribute, ast.keyword, ast.Subscript, ast.Slice,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.USub, ast.UAdd,
    ast.Not, ast.And, ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn,
    ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift, ast.Invert,
)

_PURE_BUILTINS = {
    "range": range, "len": len, "int": int, "float": float, "str": str, "abs": abs,
    "min": min, "max": max, "round": round, "sum": sum, "list": list, "reversed": reversed,
    "zip": zip, "enumerate": enumerate, "bool": bool, "ord": ord, "chr": chr,
}

_MATH_NAMES = {n for n in dir(math) if not n.startswith("_")}
# Side-effect-free methods allowed on compile-time strings/lists (e.g. LEGEND.index(ch)).
_SAFE_METHODS = {"index", "find", "count", "upper", "lower", "strip", "split", "replace", "startswith",
                 "endswith", "isdigit", "isalpha", "join"}

NotConstant = object()


class ConstEvaluator:
    def __init__(self, assets: AssetStore):
        self.assets = assets
        self.constants: Dict[str, Any] = {}
        self.functions: Dict[str, Callable[..., Any]] = dict(_PURE_BUILTINS)
        self.functions.update({
            "texture": self._texture,
            "texture_width": self._texture_width,
            "texture_height": self._texture_height,
            "sprite_sheet": self._sprite_sheet,
            "rgb": lambda r, g, b: rgb_int(int(r), int(g), int(b)),
        })
        self._current_node: Optional[ast.AST] = None

    # -- compile-time asset helpers --------------------------------------

    def _image(self, path: str, size=None, crop=None):
        image = self.assets.image(self.assets.resolve(path, self._current_node))
        if crop is not None:
            x, y, w, h = crop
            image = image.crop(int(x), int(y), int(w), int(h))
        if size is not None:
            w, h = size
            image = image.resized(int(w), int(h))
        return image

    def _texture(self, path: str, size=None, crop=None, transparent: int = -1):
        """Flat list of 0xRRGGBB ints, row-major from the top-left."""
        return image_to_colors(self._image(path, size, crop), transparent)

    def _texture_width(self, path: str, size=None, crop=None):
        return self._image(path, size, crop).width

    def _texture_height(self, path: str, size=None, crop=None):
        return self._image(path, size, crop).height

    def _sprite_sheet(self, path: str, tile_width: int, tile_height: int, transparent: int = -1):
        """Every tile of a sheet, each tile contiguous: tile k starts at k*tw*th."""
        image = self.assets.image(self.assets.resolve(path, self._current_node))
        tw, th = int(tile_width), int(tile_height)
        if image.width % tw or image.height % th:
            raise CompileError(
                f"sprite_sheet: {image.width}x{image.height} is not a multiple of the {tw}x{th} tile size",
                self._current_node)
        out = []
        for ty in range(image.height // th):
            for tx in range(image.width // tw):
                out.extend(image_to_colors(image.crop(tx * tw, ty * th, tw, th), transparent))
        return out

    # -- evaluation -------------------------------------------------------

    def is_constant(self, node: ast.AST, extra_names: Tuple[str, ...] = ()) -> bool:
        names = set(extra_names)
        for sub in ast.walk(node):
            if not isinstance(sub, _ALLOWED_NODES):
                return False
            if isinstance(sub, ast.comprehension):
                if sub.is_async:
                    return False
                for t in ast.walk(sub.target):
                    if isinstance(t, ast.Name):
                        names.add(t.id)
        for sub in ast.walk(node):
            if isinstance(sub, ast.Attribute):
                is_math = isinstance(sub.value, ast.Name) and sub.value.id == "math" and sub.attr in _MATH_NAMES
                if not is_math and sub.attr not in _SAFE_METHODS:
                    return False
            elif isinstance(sub, ast.Name):
                if sub.id in names or sub.id in self.constants or sub.id in self.functions or sub.id == "math":
                    continue
                return False
            elif isinstance(sub, ast.Call):
                f = sub.func
                if isinstance(f, ast.Name) and f.id in self.functions:
                    continue
                if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "math":
                    continue
                if isinstance(f, ast.Attribute) and f.attr in _SAFE_METHODS:
                    continue
                return False
        return True

    def evaluate(self, node: ast.expr) -> Any:
        """Evaluate or return NotConstant."""
        if not self.is_constant(node):
            return NotConstant
        namespace = dict(self.functions)
        namespace.update(self.constants)
        namespace["math"] = math
        self._current_node = node
        try:
            code = compile(ast.fix_missing_locations(ast.Expression(body=node)), "<consteval>", "eval")
            # Names go in globals so nested comprehensions can see them (they get their own scope).
            namespace["__builtins__"] = {}
            value = eval(code, namespace)  # noqa: S307 - validated AST, no builtins
        except CompileError as e:
            raise e.attach(node)
        except Exception as e:  # e.g. ZeroDivisionError in a constant expression
            raise CompileError(f"could not evaluate constant expression: {e}", node)
        finally:
            self._current_node = None
        if isinstance(value, (range, reversed, zip, enumerate)):
            value = list(value)
        return value

    @staticmethod
    def is_scalar(value: Any) -> bool:
        return isinstance(value, (int, float, str, bool)) and value is not None

    @classmethod
    def is_flat_list(cls, value: Any) -> bool:
        return isinstance(value, (list, tuple)) and all(cls.is_scalar(v) for v in value)


def scratch_value(value: Any) -> Any:
    """Convert a Python constant into the form Scratch stores."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if math.isinf(value):
            return "Infinity" if value > 0 else "-Infinity"
        if math.isnan(value):
            return "NaN"
        if value.is_integer() and abs(value) < 1e15:
            return int(value)
    return value
