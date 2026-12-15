#!/bin/bash
# 🚀 City Pulse AI - UI Launcher (macOS / Linux)
# ===============================================
# Launch City Pulse AI Dashboard

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
UI_DIR="$SCRIPT_DIR/ui"
PORT="${1:-8000}"

echo "=========================================="
echo "🚀 City Pulse AI - Dashboard Launcher"
echo "=========================================="
echo ""

# Check UI directory exists
if [ ! -d "$UI_DIR" ]; then
    echo "❌ Error: UI directory not found: $UI_DIR"
    exit 1
fi

if [ ! -f "$UI_DIR/index.html" ]; then
    echo "❌ Error: index.html not found in $UI_DIR"
    exit 1
fi

echo "✅ UI directory found: $UI_DIR"
echo ""
echo "🌐 Dashboard will be available at:"
echo "   📍 http://localhost:$PORT"
echo ""
echo "💡 Notes:"
echo "   • If port $PORT is in use, try a different port"
echo "   • To exit: Ctrl+C"
echo ""
echo "=========================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found"
    exit 1
fi

# Run
cd "$UI_DIR"
python3 -m http.server $PORT --bind 127.0.0.1
