#!/usr/bin/env bash
#
# python_to_sb3.sh - Convert Python source to Scratch SB3 file
#
# Usage: ./python_to_sb3.sh input.py output.sb3
#
# Exit codes:
#   0 - Success
#   1 - Failure (missing args, file not found, compilation error)

set -euo pipefail

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Check for correct number of arguments
if [ $# -ne 2 ]; then
    echo "ERROR: Invalid arguments"
    echo "Usage: $0 input.py output.sb3"
    exit 1
fi

INPUT_FILE="$1"
OUTPUT_FILE="$2"

# Make INPUT_FILE absolute if it's not already
if [[ "$INPUT_FILE" != /* ]]; then
    INPUT_FILE="$(pwd)/$INPUT_FILE"
fi

# Make OUTPUT_FILE absolute if it's not already
if [[ "$OUTPUT_FILE" != /* ]]; then
    OUTPUT_FILE="$(pwd)/$OUTPUT_FILE"
fi

# Check if input file exists
if [ ! -f "$INPUT_FILE" ]; then
    echo "ERROR: Input file not found: $INPUT_FILE"
    exit 1
fi

# Check if input file has .py extension
if [[ "$INPUT_FILE" != *.py ]]; then
    echo "WARNING: Input file does not have .py extension"
fi

# Create a temporary Python script that uses the compiler
TEMP_SCRIPT=$(mktemp)
trap "rm -f $TEMP_SCRIPT" EXIT

cat > "$TEMP_SCRIPT" << 'PYTHON_SCRIPT'
#!/usr/bin/env python3
import sys
import os

# Add the project root to path so we can import the compiler
project_root = sys.argv[1]
sys.path.insert(0, project_root)

from compiler.sb3_compiler import SB3Compiler

input_file = sys.argv[2]
output_file = sys.argv[3]

try:
    # Read input Python code
    with open(input_file, 'r') as f:
        python_code = f.read()

    # Compile to SB3
    compiler = SB3Compiler(embed_source=True)
    project = compiler.compile(python_code)
    compiler.save_sb3(project, output_file)

    # Output success info
    print(f"SUCCESS: Compiled {input_file} -> {output_file}")
    var_count = sum(len(t.variables) for t in compiler.targets)
    block_count = sum(len(t.blocks) for t in compiler.targets)
    print(f"Variables: {var_count}")
    print(f"Blocks: {block_count}")
    sys.exit(0)

except SyntaxError as e:
    print(f"ERROR: Python syntax error: {e}")
    sys.exit(1)
except NotImplementedError as e:
    print(f"ERROR: Unsupported Python feature: {e}")
    sys.exit(1)
except Exception as e:
    print(f"ERROR: Compilation failed: {e}")
    sys.exit(1)
PYTHON_SCRIPT

# Run the compiler
python3 "$TEMP_SCRIPT" "$PROJECT_ROOT" "$INPUT_FILE" "$OUTPUT_FILE"
