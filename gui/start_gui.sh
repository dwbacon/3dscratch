#!/bin/bash
#
# Scratch Compiler GUI Launcher
# Starts the Python server and opens the browser on Mac
#

# Configuration
PORT=8080
HOST="localhost"
URL="http://${HOST}:${PORT}"

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           ${GREEN}Scratch Compiler GUI${BLUE}                                 ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}[ERROR] Python 3 is not installed or not in PATH${NC}"
    echo "Please install Python 3: https://www.python.org/downloads/"
    exit 1
fi

# Check if the port is already in use
if lsof -Pi :${PORT} -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo -e "${YELLOW}[WARN] Port ${PORT} is already in use${NC}"
    echo ""
    echo "Options:"
    echo "  1. Kill the existing process:"
    echo "     lsof -ti :${PORT} | xargs kill -9"
    echo ""
    echo "  2. Or just open the browser if the server is already running:"
    echo -e "${BLUE}Opening browser...${NC}"
    open "${URL}"
    exit 0
fi

# Change to script directory
cd "${SCRIPT_DIR}"

echo -e "${GREEN}[INFO]${NC} Starting server on ${URL}"
echo -e "${GREEN}[INFO]${NC} Press Ctrl+C to stop the server"
echo ""

# Function to open browser after a short delay
open_browser() {
    sleep 1.5
    if command -v open &> /dev/null; then
        # macOS
        open "${URL}"
    elif command -v xdg-open &> /dev/null; then
        # Linux
        xdg-open "${URL}"
    elif command -v start &> /dev/null; then
        # Windows (Git Bash)
        start "${URL}"
    fi
}

# Open browser in background
open_browser &

# Start the Python server
python3 server.py

echo ""
echo -e "${GREEN}[INFO] Server stopped${NC}"
