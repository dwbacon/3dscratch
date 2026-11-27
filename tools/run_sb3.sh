#!/usr/bin/env bash
#
# run_sb3.sh - Execute an SB3 file and report output/errors
#
# Usage: ./run_sb3.sh program.sb3 [timeout_seconds]
#
# Options:
#   timeout_seconds - How long to run before stopping (default: 5)
#
# Output:
#   Captures and prints SAY outputs and any runtime errors
#
# Exit codes:
#   0 - Success
#   1 - Failure (file not found, runtime error, etc.)

set -euo pipefail

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Check for correct number of arguments
if [ $# -lt 1 ]; then
    echo "ERROR: Missing required argument"
    echo "Usage: $0 program.sb3 [timeout_seconds]"
    exit 1
fi

SB3_FILE="$1"
TIMEOUT_SECONDS="${2:-5}"

# Make SB3_FILE absolute if it's not already
if [[ "$SB3_FILE" != /* ]]; then
    SB3_FILE="$(pwd)/$SB3_FILE"
fi

# Check if input file exists
if [ ! -f "$SB3_FILE" ]; then
    echo "ERROR: SB3 file not found: $SB3_FILE"
    exit 1
fi

# Check if input file has .sb3 extension
if [[ "$SB3_FILE" != *.sb3 ]]; then
    echo "WARNING: File does not have .sb3 extension"
fi

# Check for Node.js
if ! command -v node &> /dev/null; then
    echo "ERROR: Node.js is required but not installed"
    exit 1
fi

# Convert timeout to milliseconds
TIMEOUT_MS=$((TIMEOUT_SECONDS * 1000))

# Path to the runner script
RUNNER_SCRIPT="$SCRIPT_DIR/sb3_runner.js"

if [ ! -f "$RUNNER_SCRIPT" ]; then
    echo "ERROR: sb3_runner.js not found at: $RUNNER_SCRIPT"
    exit 1
fi

# Run the SB3 file using the Node.js runner
# The runner outputs JSON, so we can parse and format it nicely
echo "Running: $SB3_FILE"
echo "Timeout: ${TIMEOUT_SECONDS}s"
echo "---"

# Run and capture both stdout and exit code
set +e
OUTPUT=$(node "$RUNNER_SCRIPT" "$SB3_FILE" "$TIMEOUT_MS" 2>&1)
EXIT_CODE=$?
set -e

# Process and display the output
echo "$OUTPUT" | while IFS= read -r line; do
    # Try to parse as JSON and format nicely
    if echo "$line" | python3 -c "import sys, json; json.loads(sys.stdin.read())" 2>/dev/null; then
        TYPE=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('type', 'unknown'))")

        case "$TYPE" in
            say)
                SPRITE=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('sprite', 'Unknown'))")
                MSG=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('message', ''))")
                echo "[SAY] $SPRITE: $MSG"
                ;;
            think)
                SPRITE=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('sprite', 'Unknown'))")
                MSG=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('message', ''))")
                echo "[THINK] $SPRITE: $MSG"
                ;;
            error)
                MSG=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('message', ''))")
                echo "[ERROR] $MSG"
                ;;
            info)
                MSG=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('message', ''))")
                echo "[INFO] $MSG"
                ;;
            variable)
                SPRITE=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('sprite', 'Unknown'))")
                VAR=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('variable', ''))")
                VAL=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('value', ''))")
                echo "[VAR] $SPRITE.$VAR = $VAL"
                ;;
            question)
                MSG=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('message', ''))")
                echo "[QUESTION] $MSG"
                ;;
            answer)
                MSG=$(echo "$line" | python3 -c "import sys, json; print(json.loads(sys.stdin.read()).get('message', ''))")
                echo "[ANSWER] $MSG"
                ;;
            *)
                echo "$line"
                ;;
        esac
    else
        # Not JSON, print as-is
        echo "$line"
    fi
done

echo "---"

if [ $EXIT_CODE -eq 0 ]; then
    echo "Execution completed successfully"
else
    echo "Execution failed with exit code: $EXIT_CODE"
fi

exit $EXIT_CODE
