#!/usr/bin/env python3
"""
Simple Ridges Dashboard Server - Single File
Run: python simple_dashboard_server.py
Then visit: http://localhost:8000
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import requests
import re
from urllib.parse import urlparse, parse_qs

class RidgesScoreExtractor:
    """Extract per-validator scores from Ridges.AI"""
    
    def get_scores(self, agent_id):
        """Get scores for an agent"""
        try:
            url = f"https://www.ridges.ai/agent/{agent_id}"
            resp = requests.get(url, timeout=30)
            html = resp.text
            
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
                            return self.process_evaluations(obj_data['evaluations'])
            
            return None
        except Exception as e:
            return {'error': str(e)}
    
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


class DashboardHandler(BaseHTTPRequestHandler):
    """HTTP request handler"""
    
    extractor = RidgesScoreExtractor()
    
    def do_GET(self):
        """Handle GET requests"""
        parsed = urlparse(self.path)
        
        if parsed.path == '/':
            self.serve_html()
        elif parsed.path == '/api/scores':
            params = parse_qs(parsed.query)
            agent_id = params.get('agent_id', [''])[0]
            self.serve_scores(agent_id)
        else:
            self.send_error(404)
    
    def serve_html(self):
        """Serve the dashboard HTML"""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Ridges Per-Validator Scores</title>
    <style>
        body { font-family: Arial; max-width: 1000px; margin: 50px auto; padding: 20px; }
        h1 { color: #333; }
        input { padding: 10px; width: 400px; font-size: 16px; }
        button { padding: 10px 20px; background: #4CAF50; color: white; border: none; cursor: pointer; font-size: 16px; }
        button:hover { background: #45a049; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #4CAF50; color: white; }
        .loading { color: #666; }
        .error { color: red; }
        .excellent { color: #4CAF50; font-weight: bold; }
        .good { color: #8BC34A; }
        .fair { color: #FFC107; }
        .poor { color: #F44336; }
    </style>
</head>
<body>
    <h1>🎯 Ridges.AI Per-Validator Score Dashboard</h1>
    <div>
        <input id="agentId" placeholder="Enter Agent ID" value="4d25cfec-24ce-41ff-9744-1f73a1d02cc1">
        <button onclick="loadScores()">Load Scores</button>
    </div>
    <div id="status"></div>
    <div id="results"></div>
    
    <script>
        async function loadScores() {
            const agentId = document.getElementById('agentId').value.trim();
            const status = document.getElementById('status');
            const results = document.getElementById('results');
            
            if (!agentId) {
                status.innerHTML = '<p class="error">Please enter an Agent ID</p>';
                return;
            }
            
            status.innerHTML = '<p class="loading">⏳ Loading scores...</p>';
            results.innerHTML = '';
            
            try {
                const resp = await fetch(`/api/scores?agent_id=${agentId}`);
                const data = await resp.json();
                
                if (data.error) {
                    status.innerHTML = `<p class="error">Error: ${data.error}</p>`;
                    return;
                }
                
                status.innerHTML = '<p>✅ Loaded!</p>';
                displayResults(data);
            } catch (e) {
                status.innerHTML = `<p class="error">Failed: ${e.message}</p>`;
            }
        }
        
        function displayResults(data) {
            const results = document.getElementById('results');
            
            let html = '<h2>📊 Per-Validator Scores</h2>';
            html += '<table><thead><tr>';
            html += '<th>Validator</th><th>Evaluations</th><th>Problems</th><th>Score</th><th>Status</th>';
            html += '</tr></thead><tbody>';
            
            const validators = Object.entries(data).sort((a, b) => b[1].score - a[1].score);
            
            for (const [validator, info] of validators) {
                const score = info.score_pct;
                let className = 'poor';
                let status = '✗ Poor';
                
                if (score >= 80) { className = 'excellent'; status = '✅ Excellent'; }
                else if (score >= 60) { className = 'good'; status = '✓ Good'; }
                else if (score >= 40) { className = 'fair'; status = '~ Fair'; }
                
                html += '<tr>';
                html += `<td>${validator}</td>`;
                html += `<td>${info.evaluations}</td>`;
                html += `<td>${info.passed}/${info.total}</td>`;
                html += `<td class="${className}">${score}%</td>`;
                html += `<td>${status}</td>`;
                html += '</tr>';
            }
            
            html += '</tbody></table>';
            results.innerHTML = html;
        }
        
        document.getElementById('agentId').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') loadScores();
        });
        
        // Auto-load default agent
        window.onload = () => loadScores();
    </script>
</body>
</html>"""
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def serve_scores(self, agent_id):
        """Serve scores API"""
        if not agent_id:
            self.send_json({'error': 'No agent_id provided'}, 400)
            return
        
        scores = self.extractor.get_scores(agent_id)
        
        if scores is None:
            self.send_json({'error': 'No data found for this agent'}, 404)
        else:
            self.send_json(scores, 200)
    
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
    PORT = 8000
    
    print("="*70)
    print("🚀 RIDGES DASHBOARD SERVER")
    print("="*70)
    print(f"\nServer starting on port {PORT}...")
    print(f"\n📊 Dashboard URL: http://localhost:{PORT}")
    print(f"🌐 Or visit:      http://YOUR_SERVER_IP:{PORT}")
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
