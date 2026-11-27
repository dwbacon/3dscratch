"""Compiler diagnostics with file/line context."""

from typing import Optional
import ast


class CompileError(NotImplementedError, ValueError):
    """A user-facing compile error.

    Subclasses both NotImplementedError and ValueError so older callers that
    caught either keep working.
    """

    def __init__(self, message: str, node: Optional[ast.AST] = None, filename: Optional[str] = None):
        self.raw_message = message
        self.lineno = getattr(node, "lineno", None) if node is not None else None
        self.col = getattr(node, "col_offset", None) if node is not None else None
        self.filename = filename or (getattr(node, "_scratchpy_file", None) if node is not None else None)
        super().__init__(message)

    def located(self) -> bool:
        return self.lineno is not None

    def attach(self, node: ast.AST, filename: Optional[str] = None) -> "CompileError":
        """Fill in location from `node` if this error has none yet."""
        if self.lineno is None and getattr(node, "lineno", None) is not None:
            self.lineno = node.lineno
            self.col = getattr(node, "col_offset", None)
        if self.filename is None:
            self.filename = filename or getattr(node, "_scratchpy_file", None)
        return self

    def format(self, sources: Optional[dict] = None) -> str:
        where = self.filename or "<source>"
        if self.lineno is None:
            return f"{where}: error: {self.raw_message}"
        head = f"{where}:{self.lineno}:{(self.col or 0) + 1}: error: {self.raw_message}"
        text = None
        if sources and self.filename in sources:
            lines = sources[self.filename].splitlines()
            if 0 < self.lineno <= len(lines):
                text = lines[self.lineno - 1]
        if text is None:
            return head
        caret = " " * (self.col or 0) + "^"
        return f"{head}\n    {text}\n    {caret}"

    def __str__(self) -> str:
        if self.lineno is None:
            return self.raw_message
        where = f"{self.filename}:" if self.filename else "line "
        return f"{where}{self.lineno}: {self.raw_message}"
