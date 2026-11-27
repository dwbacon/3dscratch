# Scrath Compiler Notes

## Purpose
- Scratch/Python compiler experiment with a local DSL, SB3 compiler/decompiler, GUI, MCP server, and helper scripts.
- Treat `scratch-vm/` and `scratch-parser/` as vendored dependencies unless the task explicitly targets them.

## Focus Areas
- Project-specific code lives mainly in `compiler/`, `gui/`, `mcp/`, `tools/`, and top-level sample `.py` files.
- Prefer narrow checks against the local compiler and wrappers before running vendored Scratch VM test suites.

## Commands
- Compile a DSL file: `python3 compiler/sb3_compiler.py input.py -o dist/output.sb3`
- Decompile an SB3 file: `python3 compiler/sb3_decompiler.py dist/output.sb3 output.py`
- GUI server: `python3 gui/server.py`
- Round-trip smoke test: `bash tools/roundtrip_test.sh tests/roundtrip_test_input.py dist/roundtrip_test.sb3 dist/roundtrip_test.py`

## Notes
- The path is local and contains a space, so quote paths in shell commands.
- Python list indexes in the DSL are normal 0-based Python indexes. The compiler shifts list subscripts to Scratch's 1-based list slots, so `items[0]` becomes Scratch item 1. Do not write Scratch-style loops like `for i in range(1, len + 1): items[i]`; that skips the first item and may read past the list.
