#!/bin/bash
# Miner Dominance Dashboard - Auto Deployment Script
# This script fetches latest data and starts the dashboard server

set -e  # Exit on error

echo "========================================"
echo "🚀 STARTING MINER DOMINANCE DASHBOARD"
echo "========================================"

# Navigate to project directory
cd /root/120_new/affine

# Activate virtual environment
echo "📦 Activating virtual environment..."
source .venv/bin/activate

# Fetch latest rankings
echo "📊 Fetching latest rankings from chain..."
af get-rank > 4.txt
if [ $? -eq 0 ]; then
    echo "✅ Rankings fetched successfully"
else
    echo "❌ Failed to fetch rankings"
    exit 1
fi

# Generate dominance report (fast mode, no HF fetching)
echo "🔍 Analyzing dominance relationships..."
uv run miner_dominance_analyzer.py --input 4.txt --output dominance_report.json

if [ $? -eq 0 ]; then
    echo "✅ Analysis complete"
else
    echo "❌ Analysis failed"
    exit 1
fi

# Kill any existing server
echo "🛑 Stopping existing server..."
pkill -f dominance_server.py 2>/dev/null || true

# Wait a moment for the port to be released
sleep 2

# Start the server
echo "🌐 Starting dashboard server on port 8001..."
uv run dominance_server.py --port 8001 > dashboard.log 2>&1 &

# Wait for server to start
sleep 3

# Check if server is running
if curl -s http://localhost:8001/ > /dev/null; then
    echo "✅ Dashboard server is running!"
    echo ""
    echo "========================================"
    echo "📊 DASHBOARD READY"
    echo "========================================"
    echo "🌐 Access at: http://144.172.91.169:8001/"
    echo "📝 Logs: /root/120_new/affine/dashboard.log"
    echo "🛑 To stop: pkill -f dominance_server.py"
    echo "========================================"
else
    echo "❌ Server failed to start. Check dashboard.log for errors."
    exit 1
fi

