#!/usr/bin/env python3
"""
Ridges ALL Agents Leaderboard with Per-Validator Scores
Fetches ALL agents and shows complete validator breakdown
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import requests
import re
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

class RidgesAllAgentsExtractor:
    """Extract scores for ALL agents"""
    
    def get_all_agents_from_explore(self):
        """Get all agent IDs from explore page"""
        try:
            print("Fetching all agents from explore page...")
            resp = requests.get("https://www.ridges.ai/explore", timeout=30)
            html = resp.text
            
            # Extract all unique agent IDs
            agent_ids = re.findall(r'/agent/([a-f0-9-]{36})', html)
            unique_ids = list(set(agent_ids))
            
            print(f"✓ Found {len(unique_ids)} unique agents")
            return unique_ids
        except Exception as e:
            print(f"✗ Error fetching agents: {e}")
            return []
    
    def get_agent_scores(self, agent_id):
        """Get scores for a single agent"""
        try:
            url = f"https://www.ridges.ai/agent/{agent_id}"
            resp = requests.get(url, timeout=30)
            html = resp.text
            
            # Extract agent name
            name_match = re.search(r'"agentName":"([^"]+)"', html)
            agent_name = name_match.group(1) if name_match else agent_id[:8]
            
            # Extract Next.js data
            pattern = r'self\.__next_f\.push\((.*?)\)(?=\s*</script>|self\.__next_f\.push)'
            matches = re.findall(pattern, html, re.DOTALL)
            
            for match in matches:
                if 'evaluations' in match and 'validator_hotkey' in match:
                    parsed = json.loads(match)
                    data_str = parsed[1]
                    
                    obj_start = data_str.find('{"isBenchmarkAgent"')
                    if obj_start == -1:
                        obj_start = data_str.find('{')
                    
                    if obj_start != -1:
                        brace_count = 0
                        obj_end = obj_start
                        
                        for i in range(obj_start, len(data_str)):
                            if data_str[i] == '{':
                                brace_count += 1
                            elif data_str[i] == '}':
                                brace_count -= 1
                                if brace_count == 0:
                                    obj_end = i + 1
                                    break
                        
                        obj_data = json.loads(data_str[obj_start:obj_end])
                        
                        if 'evaluations' in obj_data:
                            validators = self.process_evaluations(obj_data['evaluations'])
                            
                            # Calculate overall score
                            if validators:
                                scores = [v['score'] for v in validators.values()]
                                overall = sum(scores) / len(scores)
                            else:
                                overall = 0
                            
                            return {
                                'agent_id': agent_id,
                                'agent_name': agent_name,
                                'validators': validators,
                                'overall_score': overall
                            }
            
            return None
        except Exception as e:
            print(f"  Error with {agent_id[:8]}: {e}")
            return None
    
    def process_evaluations(self, evaluations):
        """Process evaluations into validator scores"""
        validators = {}
        
        for eval_data in evaluations:
            validator = eval_data.get('validator_hotkey', 'unknown')
            
            if validator not in validators:
                validators[validator] = {
                    'total_tests': 0,
                    'passed_tests': 0,
                    'evaluations': 0
                }
            
            validators[validator]['evaluations'] += 1
            
            for run in eval_data.get('runs', []):
                test_results = run.get('test_results')
                if test_results and isinstance(test_results, list):
                    for test in test_results:
                        validators[validator]['total_tests'] += 1
                        if test.get('status') == 'pass':
                            validators[validator]['passed_tests'] += 1
        
        # Calculate scores
        result = {}
        for validator, data in validators.items():
            score = 0
            if data['total_tests'] > 0:
                score = data['passed_tests'] / data['total_tests']
            
            result[validator] = {
                'score': score,
                'score_pct': round(score * 100, 2),
                'evaluations': data['evaluations'],
                'passed': data['passed_tests'],
                'total': data['total_tests']
            }
        
        return result
    
    def fetch_all_agents_parallel(self, agent_ids, max_workers=10):
        """Fetch all agents in parallel"""
        print(f"\nFetching scores for {len(agent_ids)} agents (parallel)...")
        
        all_data = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_id = {executor.submit(self.get_agent_scores, aid): aid for aid in agent_ids}
            
            completed = 0
            for future in as_completed(future_to_id):
                completed += 1
                if completed % 10 == 0:
                    print(f"  Progress: {completed}/{len(agent_ids)}")
                
                result = future.result()
                if result:
                    all_data.append(result)
        
        print(f"✓ Successfully fetched {len(all_data)} agents with scores\n")
        return all_data


# Global cache
CACHED_DATA = None
CACHE_TIME = None
CACHE_DURATION = 300  # 5 minutes


class DashboardHandler(BaseHTTPRequestHandler):
    """HTTP request handler"""
    
    extractor = RidgesAllAgentsExtractor()
    
    def do_GET(self):
        """Handle GET requests"""
        parsed = urlparse(self.path)
        
        if parsed.path == '/':
            self.serve_html()
        elif parsed.path == '/api/all-agents':
            self.serve_all_agents()
        elif parsed.path == '/api/refresh':
            self.refresh_data()
        else:
            self.send_error(404)
    
    def serve_all_agents(self):
        """Serve all agents data"""
        global CACHED_DATA, CACHE_TIME
        
        # Check cache
        if CACHED_DATA and CACHE_TIME and (time.time() - CACHE_TIME) < CACHE_DURATION:
            self.send_json({'cached': True, 'data': CACHED_DATA})
        else:
            # Fetch fresh data
            agent_ids = self.extractor.get_all_agents_from_explore()
            all_data = self.extractor.fetch_all_agents_parallel(agent_ids[:50])  # Limit to 50 for speed
            
            # Sort by overall score
            all_data.sort(key=lambda x: x['overall_score'], reverse=True)
            
            CACHED_DATA = all_data
            CACHE_TIME = time.time()
            
            self.send_json({'cached': False, 'data': all_data})
    
    def refresh_data(self):
        """Force refresh data"""
        global CACHED_DATA, CACHE_TIME
        CACHED_DATA = None
        CACHE_TIME = None
        
        self.send_json({'status': 'refreshed'})
    
    def serve_html(self):
        """Serve the dashboard HTML"""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Ridges All Agents Leaderboard</title>
    <style>
        body { font-family: Arial; max-width: 1600px; margin: 20px auto; padding: 20px; background: #f5f5f5; }
        h1 { color: #333; text-align: center; }
        .controls { text-align: center; margin: 20px 0; }
        button { padding: 10px 20px; background: #4CAF50; color: white; border: none; cursor: pointer; font-size: 16px; margin: 5px; border-radius: 4px; }
        button:hover { opacity: 0.8; }
        .refresh-btn { background: #2196F3; }
        table { width: 100%; border-collapse: collapse; background: white; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        th, td { padding: 10px; text-align: left; border: 1px solid #ddd; font-size: 14px; }
        th { background: #4CAF50; color: white; position: sticky; top: 0; z-index: 10; }
        tr:hover { background: #f5f5f5; }
        .agent-col { font-weight: bold; width: 150px; }
        .excellent { background: #4CAF50; color: white; }
        .good { background: #8BC34A; color: white; }
        .fair { background: #FFC107; }
        .poor { background: #F44336; color: white; }
        .loading { text-align: center; padding: 50px; font-size: 18px; color: #666; }
        .stats { background: white; padding: 15px; margin: 20px 0; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
        .stat-card { padding: 15px; background: #f9f9f9; border-radius: 4px; border-left: 4px solid #4CAF50; }
        .stat-title { font-size: 14px; color: #666; }
        .stat-value { font-size: 24px; font-weight: bold; color: #333; }
        #results { overflow-x: auto; }
        .rank { font-weight: bold; color: #666; }
    </style>
</head>
<body>
    <h1>🏆 Ridges All Agents Leaderboard with Per-Validator Scores</h1>
    
    <div class="controls">
        <button onclick="loadData()">📊 Load All Agents</button>
        <button onclick="refreshData()" class="refresh-btn">🔄 Force Refresh</button>
    </div>
    
    <div id="status"></div>
    <div id="stats"></div>
    <div id="results"></div>
    
    <script>
        async function loadData() {
            document.getElementById('status').innerHTML = '<p class="loading">⏳ Loading all agents... This may take 30-60 seconds...</p>';
            document.getElementById('results').innerHTML = '';
            document.getElementById('stats').innerHTML = '';
            
            try {
                const resp = await fetch('/api/all-agents');
                const json = await resp.json();
                
                if (json.cached) {
                    document.getElementById('status').innerHTML = '<p>✅ Loaded from cache! <button onclick="refreshData()">🔄 Refresh</button></p>';
                } else {
                    document.getElementById('status').innerHTML = '<p>✅ Loaded fresh data!</p>';
                }
                
                displayResults(json.data);
            } catch (e) {
                document.getElementById('status').innerHTML = '<p style="color:red">Error: ' + e.message + '</p>';
            }
        }
        
        async function refreshData() {
            await fetch('/api/refresh');
            loadData();
        }
        
        function displayResults(data) {
            if (!data || data.length === 0) {
                document.getElementById('results').innerHTML = '<p>No data available</p>';
                return;
            }
            
            // Show stats
            const totalAgents = data.length;
            const avgScore = (data.reduce((sum, a) => sum + a.overall_score, 0) / totalAgents * 100).toFixed(2);
            const topScore = (data[0].overall_score * 100).toFixed(2);
            
            // Count validators
            const allValidators = new Set();
            data.forEach(agent => {
                Object.keys(agent.validators).forEach(v => allValidators.add(v));
            });
            
            document.getElementById('stats').innerHTML = `
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-title">Total Agents</div>
                        <div class="stat-value">${totalAgents}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-title">Unique Validators</div>
                        <div class="stat-value">${allValidators.size}</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-title">Average Score</div>
                        <div class="stat-value">${avgScore}%</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-title">Top Score</div>
                        <div class="stat-value">${topScore}%</div>
                    </div>
                </div>
            `;
            
            // Get all unique validators
            const validators = Array.from(allValidators);
            
            // Build table
            let html = '<h2>📊 Complete Leaderboard</h2>';
            html += '<table><thead><tr>';
            html += '<th>Rank</th><th class="agent-col">Agent</th><th>Overall</th>';
            validators.forEach(v => {
                html += '<th>' + (v.length > 20 ? v.substring(0, 17) + '...' : v) + '</th>';
            });
            html += '</tr></thead><tbody>';
            
            // Rows
            data.forEach((agent, idx) => {
                html += '<tr>';
                html += '<td class="rank">#' + (idx + 1) + '</td>';
                html += '<td class="agent-col">' + agent.agent_name + '</td>';
                
                const overall = (agent.overall_score * 100).toFixed(2);
                let overallClass = 'poor';
                if (overall >= 80) overallClass = 'excellent';
                else if (overall >= 60) overallClass = 'good';
                else if (overall >= 40) overallClass = 'fair';
                
                html += '<td class="' + overallClass + '">' + overall + '%</td>';
                
                // Validator scores
                validators.forEach(v => {
                    if (agent.validators[v]) {
                        const score = agent.validators[v].score_pct;
                        let className = 'poor';
                        if (score >= 80) className = 'excellent';
                        else if (score >= 60) className = 'good';
                        else if (score >= 40) className = 'fair';
                        
                        html += '<td class="' + className + '">' + score + '%</td>';
                    } else {
                        html += '<td>-</td>';
                    }
                });
                
                html += '</tr>';
            });
            
            html += '</tbody></table>';
            document.getElementById('results').innerHTML = html;
        }
        
        // Auto-load on page load
        window.onload = () => loadData();
    </script>
</body>
</html>"""
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def send_json(self, data, status=200):
        """Send JSON response"""
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def log_message(self, format, *args):
        """Customize logging"""
        print(f"[{self.date_time_string()}] {format % args}")


def main():
    PORT = 8002
    
    print("="*70)
    print("🚀 RIDGES ALL AGENTS LEADERBOARD")
    print("="*70)
    print(f"\nServer starting on port {PORT}...")
    print(f"\n🏆 Dashboard URL: http://localhost:{PORT}")
    print(f"🌐 Or visit:      http://YOUR_SERVER_IP:{PORT}")
    print("\nShows ALL agents with per-validator scores!")
    print("\nPress Ctrl+C to stop")
    print("="*70 + "\n")
    
    server = HTTPServer(('0.0.0.0', PORT), DashboardHandler)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped")
        server.shutdown()


if __name__ == '__main__':
    main()
