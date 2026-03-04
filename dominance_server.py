#!/usr/bin/env python3
"""
Miner Dominance API Server

Flask server that provides:
1. API endpoints for fetching latest miner data
2. Auto-refresh capability from `af get-rank` command
3. Real-time dominance analysis
4. Serves the dashboard

Usage:
    python3 dominance_server.py
"""

from flask import Flask, jsonify, send_file, request
from flask_cors import CORS
import subprocess
import json
import os
from pathlib import Path
from datetime import datetime
import threading
import time

# Import our analyzer
from miner_dominance_analyzer import MinerDominanceAnalyzer

app = Flask(__name__)
CORS(app)

# Configuration
RANKING_FILE = "4.txt"
REPORT_FILE = "dominance_report.json"
AUTO_REFRESH_INTERVAL = 0  # Disabled - set to 0 to disable auto-refresh
AF_COMMAND = "/root/120_new/affine/.venv/bin/af"  # Full path to af command

class DominanceService:
    """Service to manage dominance data."""
    
    def __init__(self):
        self.last_update = None
        self.is_updating = False
        self.error = None
        
    def fetch_latest_rankings(self) -> bool:
        """Fetch latest rankings using `af get-rank` command."""
        try:
            print(f"🔄 Fetching latest rankings...")
            result = subprocess.run(
                [AF_COMMAND, 'get-rank'],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                with open(RANKING_FILE, 'w') as f:
                    f.write(result.stdout)
                print(f"✅ Rankings saved to {RANKING_FILE}")
                return True
            else:
                self.error = f"Command failed: {result.stderr}"
                print(f"❌ {self.error}")
                return False
                
        except subprocess.TimeoutExpired:
            self.error = "Command timeout (>30s)"
            print(f"❌ {self.error}")
            return False
        except FileNotFoundError:
            self.error = "Command 'af' not found. Make sure affine CLI is installed."
            print(f"❌ {self.error}")
            return False
        except Exception as e:
            self.error = str(e)
            print(f"❌ Error: {e}")
            return False
    
    def analyze_rankings(self, skip_hf: bool = False) -> bool:
        """Analyze rankings and generate report."""
        try:
            print(f"📊 Analyzing rankings...")
            self.is_updating = True
            
            analyzer = MinerDominanceAnalyzer(ranking_file=RANKING_FILE)
            analyzer.parse_ranking_table()
            
            # Always call generate_report, just pass skip_hf flag
            analyzer.generate_report(output_file=REPORT_FILE, skip_hf=skip_hf)
            
            self.last_update = datetime.now()
            self.error = None
            self.is_updating = False
            print(f"✅ Analysis complete (HF: {'enabled' if not skip_hf else 'skipped'})")
            return True
            
        except Exception as e:
            self.error = str(e)
            self.is_updating = False
            print(f"❌ Analysis error: {e}")
            return False
    
    def update_all(self, skip_hf: bool = False) -> dict:
        """Fetch rankings and analyze."""
        if self.is_updating:
            return {
                "success": False,
                "message": "Update already in progress"
            }
        
        start_time = time.time()
        
        # Fetch rankings
        if not self.fetch_latest_rankings():
            return {
                "success": False,
                "message": f"Failed to fetch rankings: {self.error}"
            }
        
        # Analyze
        if not self.analyze_rankings(skip_hf=skip_hf):
            return {
                "success": False,
                "message": f"Failed to analyze: {self.error}"
            }
        
        elapsed = time.time() - start_time
        
        return {
            "success": True,
            "message": f"Updated successfully in {elapsed:.1f}s",
            "last_update": self.last_update.isoformat(),
            "duration": elapsed
        }

service = DominanceService()

# API Routes

@app.route('/')
def index():
    """Serve the dashboard."""
    response = send_file('dominance_dashboard.html')
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/api/report')
def get_report():
    """Get the current dominance report."""
    try:
        if not os.path.exists(REPORT_FILE):
            return jsonify({
                "error": "No report available. Click 'Refresh Data' to generate."
            }), 404
        
        with open(REPORT_FILE, 'r') as f:
            report = json.load(f)
        
        # Add metadata
        report["metadata"] = {
            "last_update": service.last_update.isoformat() if service.last_update else None,
            "is_updating": service.is_updating
        }
        
        return jsonify(report)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/refresh', methods=['POST'])
def refresh_data():
    """Manually trigger data refresh."""
    try:
        # When user clicks refresh button, FETCH HF info by default
        skip_hf = request.json.get('skip_hf', False) if request.json else False
        
        # Run in background thread
        def update_task():
            service.update_all(skip_hf=skip_hf)
        
        thread = threading.Thread(target=update_task)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "success": True,
            "message": "Update started in background"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

@app.route('/api/status')
def get_status():
    """Get server status."""
    return jsonify({
        "is_updating": service.is_updating,
        "last_update": service.last_update.isoformat() if service.last_update else None,
        "error": service.error,
        "report_exists": os.path.exists(REPORT_FILE)
    })

@app.route('/api/rankings/raw')
def get_raw_rankings():
    """Get raw ranking table."""
    try:
        if not os.path.exists(RANKING_FILE):
            return jsonify({"error": "No rankings available"}), 404
        
        with open(RANKING_FILE, 'r') as f:
            return jsonify({
                "content": f.read(),
                "file": RANKING_FILE
            })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def auto_refresh_task():
    """Background task to auto-refresh data."""
    if AUTO_REFRESH_INTERVAL <= 0:
        print(f"⏸️  Auto-refresh disabled")
        return
    
    print(f"🔄 Auto-refresh enabled (interval: {AUTO_REFRESH_INTERVAL}s)")
    
    while True:
        time.sleep(AUTO_REFRESH_INTERVAL)
        if not service.is_updating:
            print(f"\n⏰ Auto-refresh triggered at {datetime.now()}")
            service.update_all(skip_hf=True)

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Miner Dominance Dashboard Server')
    parser.add_argument('--port', type=int, default=8001, help='Port to run server on')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--no-auto-refresh', action='store_true', help='Disable auto-refresh')
    parser.add_argument('--refresh-interval', type=int, default=300, help='Auto-refresh interval in seconds')
    
    args = parser.parse_args()
    
    AUTO_REFRESH_INTERVAL = args.refresh_interval
    
    print("="*70)
    print("🏆 MINER DOMINANCE DASHBOARD SERVER")
    print("="*70)
    print(f"🌐 Server: http://{args.host}:{args.port}")
    print(f"📊 Dashboard: http://{args.host}:{args.port}/")
    print(f"🔄 Auto-refresh: {'Enabled' if not args.no_auto_refresh else 'Disabled'}")
    if not args.no_auto_refresh:
        print(f"⏱️  Refresh interval: {AUTO_REFRESH_INTERVAL}s")
    print("="*70)
    
    # Initial data load
    if os.path.exists(REPORT_FILE):
        print("📂 Loading existing report...")
        service.last_update = datetime.fromtimestamp(os.path.getmtime(REPORT_FILE))
    else:
        print("📥 Fetching initial data...")
        service.update_all(skip_hf=True)
    
    # Start auto-refresh thread
    if not args.no_auto_refresh:
        refresh_thread = threading.Thread(target=auto_refresh_task)
        refresh_thread.daemon = True
        refresh_thread.start()
    
    # Start server
    app.run(host=args.host, port=args.port, debug=False)

