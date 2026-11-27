"""
SB3 Compiler - Python to Scratch 3.0 Compiler

This module provides functionality to compile Python code to Scratch SB3 files.
"""

from .sb3_compiler import (
    SB3Compiler,
    SB3Block,
    compile_code,
    compile_file,
)

__all__ = [
    'SB3Compiler',
    'SB3Block',
    'compile_code',
    'compile_file',
]

__version__ = '1.0.0'
