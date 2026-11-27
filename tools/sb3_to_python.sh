#!/bin/bash
# SB3 to Python CLI Wrapper
# Usage: ./sb3_to_python.sh input.sb3 output.py
#
# Converts a Scratch 3.0 SB3 file back to Python code.
#
# Exit codes:
#   0 - Success
#   1 - Invalid arguments
#   2 - Input file not found
#   3 - Decompilation failed

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DECOMPILER="$PROJECT_ROOT/compiler/sb3_decompiler.py"

usage() {
    echo "Usage: $0 <input.sb3> <output.py>"
    echo ""
    echo "Decompiles a Scratch 3.0 SB3 file to Python code."
    echo ""
    echo "Arguments:"
    echo "  input.sb3   - Path to the input SB3 file"
    echo "  output.py   - Path for the output Python file"
    echo ""
    echo "Example:"
    echo "  $0 project.sb3 decompiled.py"
}

# Check arguments
if [ $# -lt 2 ]; then
    echo "ERROR: Missing required arguments" >&2
    usage >&2
    exit 1
fi

INPUT_SB3="$1"
OUTPUT_PY="$2"

# Check input file exists
if [ ! -f "$INPUT_SB3" ]; then
    echo "ERROR: Input file not found: $INPUT_SB3" >&2
    exit 2
fi

# Check decompiler exists
if [ ! -f "$DECOMPILER" ]; then
    echo "ERROR: Decompiler not found at: $DECOMPILER" >&2
    exit 3
fi

# Run the decompiler
if python3 "$DECOMPILER" "$INPUT_SB3" "$OUTPUT_PY"; then
    echo "SUCCESS: Decompiled $INPUT_SB3 to $OUTPUT_PY"
    exit 0
else
    echo "ERROR: Decompilation failed" >&2
    exit 3
fi
