#!/bin/bash
# Roundtrip Testing Tool
# Usage: ./roundtrip_test.sh source.py [--semantic|--source] [--json]
#
# Tests the Python -> SB3 -> Python compilation roundtrip.
# Useful for finding compilation bugs.
#
# Process:
#   1. Compile Python to SB3
#   2. Decompile SB3 back to Python
#   3. Semantic mode (default): recompile decompiled Python and fail on TODOs
#   4. Source mode: legacy embedded-source textual comparison
#
# Exit codes:
#   0 - Test passed (no significant differences)
#   1 - Test failed (differences found)
#   2 - Invalid arguments or file not found
#   3 - Compilation error
#   4 - Decompilation error

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
COMPILER="$PROJECT_ROOT/compiler/sb3_compiler.py"
DECOMPILER="$PROJECT_ROOT/compiler/sb3_decompiler.py"

# Output format: json or text
OUTPUT_FORMAT="${OUTPUT_FORMAT:-text}"
ROUNDTRIP_MODE="${ROUNDTRIP_MODE:-semantic}"

usage() {
    echo "Usage: $0 <source.py> [--semantic|--source|--mode MODE] [--json]"
    echo ""
    echo "Tests Python -> SB3 -> Python roundtrip compilation."
    echo "Default mode is semantic: the compiler does not embed source, then the"
    echo "decompiled Python must compile back without TODO markers."
    echo ""
    echo "Arguments:"
    echo "  source.py   - Path to the input Python file"
    echo "  --semantic  - Decompile actual SB3 blocks and recompile the result (default)"
    echo "  --source    - Legacy mode: embed source and compare text"
    echo "  --mode MODE - Set mode to 'semantic' or 'source'"
    echo "  --json      - Output results in JSON format"
    echo ""
    echo "Environment variables:"
    echo "  OUTPUT_FORMAT - Set to 'json' for JSON output (default: text)"
    echo "  ROUNDTRIP_MODE - Set to 'semantic' or 'source' (default: semantic)"
    echo ""
    echo "Example:"
    echo "  $0 test.py"
    echo "  $0 test.py --source"
    echo "  $0 test.py --json"
    echo "  OUTPUT_FORMAT=json $0 test.py"
}

# Parse arguments
if [ $# -lt 1 ]; then
    echo "ERROR: Missing required argument" >&2
    usage >&2
    exit 2
fi

SOURCE_PY="$1"
shift

while [ $# -gt 0 ]; do
    case "$1" in
        --json)
            OUTPUT_FORMAT="json"
            ;;
        --semantic)
            ROUNDTRIP_MODE="semantic"
            ;;
        --source|--legacy-source)
            ROUNDTRIP_MODE="source"
            ;;
        --mode)
            shift
            if [ $# -eq 0 ]; then
                echo "ERROR: --mode requires 'semantic' or 'source'" >&2
                exit 2
            fi
            ROUNDTRIP_MODE="$1"
            ;;
        *)
            # Keep compatibility with older smoke commands that passed output paths.
            ;;
    esac
    shift
done

if [ "$ROUNDTRIP_MODE" != "semantic" ] && [ "$ROUNDTRIP_MODE" != "source" ]; then
    echo "ERROR: ROUNDTRIP_MODE must be 'semantic' or 'source' (got '$ROUNDTRIP_MODE')" >&2
    exit 2
fi

# Check source file exists
if [ ! -f "$SOURCE_PY" ]; then
    if [ "$OUTPUT_FORMAT" = "json" ]; then
        echo '{"success": false, "error": "Source file not found: '"$SOURCE_PY"'"}'
    else
        echo "ERROR: Source file not found: $SOURCE_PY" >&2
    fi
    exit 2
fi

# Check compiler exists
if [ ! -f "$COMPILER" ]; then
    if [ "$OUTPUT_FORMAT" = "json" ]; then
        echo '{"success": false, "error": "Compiler not found: '"$COMPILER"'"}'
    else
        echo "ERROR: Compiler not found: $COMPILER" >&2
    fi
    exit 3
fi

# Check decompiler exists
if [ ! -f "$DECOMPILER" ]; then
    if [ "$OUTPUT_FORMAT" = "json" ]; then
        echo '{"success": false, "error": "Decompiler not found: '"$DECOMPILER"'"}'
    else
        echo "ERROR: Decompiler not found: $DECOMPILER" >&2
    fi
    exit 4
fi

# Create temp directory for intermediate files
TEMP_DIR=$(mktemp -d)
trap "rm -rf $TEMP_DIR" EXIT

# Also create output directory for saving results
OUTPUT_DIR="$PROJECT_ROOT/dist/roundtrip"
mkdir -p "$OUTPUT_DIR"

INTERMEDIATE_SB3="$TEMP_DIR/intermediate.sb3"
DECOMPILED_PY="$TEMP_DIR/decompiled.py"
RECOMPILED_SB3="$TEMP_DIR/recompiled.sb3"

# Read original source
ORIGINAL_CODE=$(cat "$SOURCE_PY")

# Step 1: Compile Python to SB3
# Create a wrapper that uses the compiler
COMPILE_SCRIPT="$TEMP_DIR/compile.py"
cat > "$COMPILE_SCRIPT" << 'COMPILE_EOF'
import sys
sys.path.insert(0, sys.argv[1])
from compiler.sb3_compiler import SB3Compiler

with open(sys.argv[2], 'r') as f:
    python_code = f.read()

embed_source = sys.argv[4].lower() == "true"
compiler = SB3Compiler(embed_source=embed_source)
project = compiler.compile(python_code)
compiler.save_sb3(project, sys.argv[3])
print("Compilation successful")
COMPILE_EOF

EMBED_SOURCE="false"
if [ "$ROUNDTRIP_MODE" = "source" ]; then
    EMBED_SOURCE="true"
fi

COMPILE_FAILED=false
if [ "$OUTPUT_FORMAT" = "json" ]; then
    # Suppress stdout in JSON mode
    if ! python3 "$COMPILE_SCRIPT" "$PROJECT_ROOT" "$SOURCE_PY" "$INTERMEDIATE_SB3" "$EMBED_SOURCE" >/dev/null 2>"$TEMP_DIR/compile_error.txt"; then
        COMPILE_FAILED=true
    fi
else
    if ! python3 "$COMPILE_SCRIPT" "$PROJECT_ROOT" "$SOURCE_PY" "$INTERMEDIATE_SB3" "$EMBED_SOURCE" 2>"$TEMP_DIR/compile_error.txt"; then
        COMPILE_FAILED=true
    fi
fi

if [ "$COMPILE_FAILED" = "true" ]; then
    COMPILE_ERROR=$(cat "$TEMP_DIR/compile_error.txt")
    if [ "$OUTPUT_FORMAT" = "json" ]; then
        # Escape the error for JSON
        ESCAPED_ERROR=$(echo "$COMPILE_ERROR" | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read()))')
        echo '{"success": false, "stage": "compilation", "error": '"$ESCAPED_ERROR"', "original_code": '"$(echo "$ORIGINAL_CODE" | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read()))')"'}'
    else
        echo "=========================================="
        echo "ROUNDTRIP TEST FAILED - COMPILATION ERROR"
        echo "=========================================="
        echo ""
        echo "Source file: $SOURCE_PY"
        echo ""
        echo "Original code:"
        echo "---"
        echo "$ORIGINAL_CODE"
        echo "---"
        echo ""
        echo "Compilation error:"
        echo "$COMPILE_ERROR"
    fi
    exit 3
fi

# Step 2: Decompile SB3 back to Python
DECOMPILE_FAILED=false
if [ "$OUTPUT_FORMAT" = "json" ]; then
    # Suppress stdout in JSON mode
    if ! python3 "$DECOMPILER" "$INTERMEDIATE_SB3" "$DECOMPILED_PY" >/dev/null 2>"$TEMP_DIR/decompile_error.txt"; then
        DECOMPILE_FAILED=true
    fi
else
    if ! python3 "$DECOMPILER" "$INTERMEDIATE_SB3" "$DECOMPILED_PY" 2>"$TEMP_DIR/decompile_error.txt"; then
        DECOMPILE_FAILED=true
    fi
fi

if [ "$DECOMPILE_FAILED" = "true" ]; then
    DECOMPILE_ERROR=$(cat "$TEMP_DIR/decompile_error.txt")
    if [ "$OUTPUT_FORMAT" = "json" ]; then
        ESCAPED_ERROR=$(echo "$DECOMPILE_ERROR" | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read()))')
        echo '{"success": false, "stage": "decompilation", "error": '"$ESCAPED_ERROR"', "original_code": '"$(echo "$ORIGINAL_CODE" | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read()))')"'}'
    else
        echo "============================================"
        echo "ROUNDTRIP TEST FAILED - DECOMPILATION ERROR"
        echo "============================================"
        echo ""
        echo "Source file: $SOURCE_PY"
        echo ""
        echo "Original code:"
        echo "---"
        echo "$ORIGINAL_CODE"
        echo "---"
        echo ""
        echo "Decompilation error:"
        echo "$DECOMPILE_ERROR"
    fi
    exit 4
fi

# Read decompiled code
DECOMPILED_CODE=$(cat "$DECOMPILED_PY")

# Step 3: Compare original vs decompiled, and in semantic mode validate the
# decompiled code by compiling it back without relying on embedded source.
normalize_code() {
    # Remove leading/trailing whitespace, normalize blank lines
    echo "$1" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' | grep -v '^$' | cat -s
}

NORMALIZED_ORIGINAL=$(normalize_code "$ORIGINAL_CODE")
NORMALIZED_DECOMPILED=$(normalize_code "$DECOMPILED_CODE")

# Generate diff
DIFF_OUTPUT=$(diff <(echo "$NORMALIZED_ORIGINAL") <(echo "$NORMALIZED_DECOMPILED") 2>/dev/null || true)
printf "%s" "$DIFF_OUTPUT" > "$TEMP_DIR/diff.txt"

TODO_OUTPUT=$(grep -n "# TODO:" "$DECOMPILED_PY" 2>/dev/null || true)
printf "%s" "$TODO_OUTPUT" > "$TEMP_DIR/todo.txt"

RECOMPILE_FAILED=false
RECOMPILE_ERROR=""
if [ "$ROUNDTRIP_MODE" = "semantic" ]; then
    if ! python3 "$COMPILE_SCRIPT" "$PROJECT_ROOT" "$DECOMPILED_PY" "$RECOMPILED_SB3" "false" >/dev/null 2>"$TEMP_DIR/recompile_error.txt"; then
        RECOMPILE_FAILED=true
        RECOMPILE_ERROR=$(cat "$TEMP_DIR/recompile_error.txt")
    fi
fi

# Determine pass/fail
if [ "$ROUNDTRIP_MODE" = "source" ]; then
    if [ -z "$DIFF_OUTPUT" ]; then
        TEST_PASSED=true
        STATUS="PASS"
    else
        TEST_PASSED=false
        STATUS="FAIL"
    fi
else
    if [ "$RECOMPILE_FAILED" = "false" ] && [ -z "$TODO_OUTPUT" ]; then
        TEST_PASSED=true
        STATUS="PASS"
    else
        TEST_PASSED=false
        STATUS="FAIL"
    fi
fi

# Output results
if [ "$OUTPUT_FORMAT" = "json" ]; then
    # Generate JSON output
    python3 - "$SOURCE_PY" "$DECOMPILED_PY" "$TEMP_DIR/diff.txt" "$TEMP_DIR/todo.txt" "$TEMP_DIR/recompile_error.txt" << PYTHON_EOF
import json
import sys
from pathlib import Path

source_path = Path(sys.argv[1])
decompiled_path = Path(sys.argv[2])
diff_path = Path(sys.argv[3])
todo_path = Path(sys.argv[4])
recompile_error_path = Path(sys.argv[5])

original = source_path.read_text()
decompiled = decompiled_path.read_text()
diff = diff_path.read_text()
todo = todo_path.read_text()
recompile_error = recompile_error_path.read_text() if recompile_error_path.exists() else ""
passed = $( [ "$TEST_PASSED" = "true" ] && echo "True" || echo "False" )
semantic_validated = $( [ "$ROUNDTRIP_MODE" = "semantic" ] && [ "$RECOMPILE_FAILED" = "false" ] && echo "True" || echo "False" )

result = {
    "success": True,
    "test_passed": passed,
    "status": "$STATUS",
    "mode": "$ROUNDTRIP_MODE",
    "embedded_source": $( [ "$EMBED_SOURCE" = "true" ] && echo "True" || echo "False" ),
    "semantic_validated": semantic_validated,
    "source_file": "$SOURCE_PY",
    "original_code": original.strip(),
    "decompiled_code": decompiled.strip(),
    "differences": diff.strip() if diff.strip() else None,
    "todo_markers": todo.strip() if todo.strip() else None,
    "recompile_error": recompile_error.strip() if recompile_error.strip() else None,
    "intermediate_sb3": "$INTERMEDIATE_SB3"
}

print(json.dumps(result, indent=2))
PYTHON_EOF
else
    # Generate text output
    echo "=========================================="
    echo "ROUNDTRIP TEST RESULT: $STATUS ($ROUNDTRIP_MODE mode)"
    echo "=========================================="
    echo ""
    echo "Source file: $SOURCE_PY"
    echo "Embedded source: $EMBED_SOURCE"
    if [ "$ROUNDTRIP_MODE" = "semantic" ]; then
        echo "Semantic validation: decompiled code recompiles and contains no TODO markers"
    fi
    echo ""
    echo "--- ORIGINAL CODE ---"
    echo "$ORIGINAL_CODE"
    echo "---------------------"
    echo ""
    echo "--- DECOMPILED CODE ---"
    echo "$DECOMPILED_CODE"
    echo "-----------------------"
    echo ""

    if [ -n "$DIFF_OUTPUT" ]; then
        if [ "$ROUNDTRIP_MODE" = "semantic" ]; then
            echo "--- SOURCE/DECOMPILED DIFFERENCES (informational) ---"
        else
            echo "--- DIFFERENCES ---"
        fi
        echo "$DIFF_OUTPUT"
        echo "-------------------"
        echo ""
    elif [ "$ROUNDTRIP_MODE" = "source" ]; then
        echo "No significant differences found."
        echo ""
    fi

    if [ -n "$TODO_OUTPUT" ]; then
        echo "--- TODO MARKERS ---"
        echo "$TODO_OUTPUT"
        echo "--------------------"
        echo ""
    fi

    if [ "$RECOMPILE_FAILED" = "true" ]; then
        echo "--- SEMANTIC RECOMPILE ERROR ---"
        echo "$RECOMPILE_ERROR"
        echo "--------------------------------"
        echo ""
    fi

    if [ "$TEST_PASSED" = "true" ]; then
        echo "STATUS: PASS"
    else
        echo "STATUS: FAIL"
        if [ "$ROUNDTRIP_MODE" = "source" ]; then
            echo ""
            echo "Note: Some differences may be expected due to:"
            echo "  - Scratch block semantics (e.g., say -> print)"
            echo "  - Expression simplification"
            echo "  - Comment removal"
            echo "  - Whitespace normalization"
        fi
    fi
fi

# Exit with appropriate code
if [ "$TEST_PASSED" = "true" ]; then
    exit 0
else
    exit 1
fi
