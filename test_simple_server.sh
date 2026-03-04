#!/bin/bash
echo "Testing simple dashboard server..."
echo ""

# Start server in background
python3 simple_dashboard_server.py &
SERVER_PID=$!

# Wait for it to start
sleep 3

# Test the API
echo "Fetching scores..."
curl -s "http://localhost:8000/api/scores?agent_id=4d25cfec-24ce-41ff-9744-1f73a1d02cc1" | head -20

# Stop server
kill $SERVER_PID 2>/dev/null
wait $SERVER_PID 2>/dev/null

echo ""
echo "✅ Server test complete!"
