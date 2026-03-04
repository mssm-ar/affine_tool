#!/bin/bash

echo "================================================"
echo "Ridges.AI Dashboard - Production Server Setup"
echo "================================================"
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Check if port is specified
PORT=${PORT:-5000}

echo ""
echo "🚀 Starting Ridges Dashboard server..."
echo "   Port: $PORT"
echo "   Access at: http://YOUR_SERVER_IP:$PORT"
echo ""
echo "Press Ctrl+C to stop"
echo "================================================"
echo ""

# Run with gunicorn for production
gunicorn ridges_web_dashboard:app \
    --bind 0.0.0.0:$PORT \
    --workers 4 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
