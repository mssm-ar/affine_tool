#!/bin/bash
# Stop the Miner Dominance Dashboard server

echo "🛑 Stopping Miner Dominance Dashboard..."

pkill -f dominance_server.py

if [ $? -eq 0 ]; then
    echo "✅ Dashboard server stopped"
else
    echo "ℹ️  No server was running"
fi








