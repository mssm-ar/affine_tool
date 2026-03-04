#!/usr/bin/env python3
"""
Ridges Multi-Agent Comparison Dashboard
Compare multiple agents' scores across validators
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import requests
import re
from urllib.parse import urlparse, parse_qs

class RidgesScoreExtractor:
    """Extract per-validator scores from Ridges.AI"""
    
    def get_agent_list(self):
        """Get list of agents from explore page"""
        try:
            resp = requests.get("https://www.ridges.ai/explore", timeout=30)
            html = resp.text
            
            # Extract agent IDs
            agent_ids = re.findall(r'/agent/([a-f0-9-]{36})', html)
            unique_ids = list(set(agent_ids))
            
            # Get agent names
            agents = []
            for agent_id in unique_ids[:20]:  # Top 20 agents
                try:
                    agent_resp = requests.get(f"https://www.ridges.ai/agent/{agent_id}", timeout=10)
                    # Try to extract agent name from page
                    name_match = re.search(r'"agentName":"([^"]+)"', agent_resp.text)
                    if name_match:
                        agents.append({
                            'id': agent_id,
                            'name': name_match.group(1)
                        })
                except:
                    continue
            
            return agents
        except:
            return []
    
    def get_scores(self, agent_id):
        """Get scores for an agent"""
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
                            return {
                                'agent_name': agent_name,
                                'agent_id': agent_id,
                                'validators': self.process_evaluations(obj_data['evaluations'])
                            }
            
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
        elif parsed.path == '/api/compare':
            params = parse_qs(parsed.query)
            agent_ids = params.get('agents', [''])[0].split(',')
            self.serve_comparison(agent_ids)
        else:
            self.send_error(404)
    
    def serve_html(self):
        """Serve the dashboard HTML"""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Ridges Multi-Agent Comparison</title>
    <style>
        body { font-family: Arial; max-width: 1400px; margin: 20px auto; padding: 20px; }
        h1 { color: #333; text-align: center; }
        .input-section { background: #f5f5f5; padding: 20px; border-radius: 8px; margin: 20px 0; }
        .agent-input { display: flex; gap: 10px; margin: 10px 0; align-items: center; }
        .agent-input input { flex: 1; padding: 10px; font-size: 14px; }
        .agent-input button { padding: 10px; background: #f44336; color: white; border: none; cursor: pointer; }
        button { padding: 10px 20px; background: #4CAF50; color: white; border: none; cursor: pointer; font-size: 16px; margin: 5px; }
        button:hover { opacity: 0.8; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; background: white; }
        th, td { padding: 12px; text-align: left; border: 1px solid #ddd; }
        th { background: #4CAF50; color: white; position: sticky; top: 0; }
        .validator-col { background: #f9f9f9; font-weight: bold; }
        .excellent { background: #4CAF50; color: white; }
        .good { background: #8BC34A; color: white; }
        .fair { background: #FFC107; }
        .poor { background: #F44336; color: white; }
        .loading { text-align: center; color: #666; padding: 20px; }
        .error { color: red; padding: 10px; }
        #results { overflow-x: auto; }
    </style>
</head>
<body>
    <h1>🎯 Ridges Multi-Agent Validator Comparison</h1>
    
    <div class="input-section">
        <h3>Enter Agent IDs to Compare:</h3>
        <div id="agentInputs">
            <div class="agent-input">
                <input type="text" placeholder="Agent ID" value="4d25cfec-24ce-41ff-9744-1f73a1d02cc1">
            </div>
            <div class="agent-input">
                <input type="text" placeholder="Agent ID" value="e44fe987-006f-469a-a7d4-de071ccd2cd3">
            </div>
        </div>
        <button onclick="addAgentInput()">+ Add Another Agent</button>
        <button onclick="compareAgents()" style="background: #2196F3;">📊 Compare All Agents</button>
    </div>
    
    <div id="status"></div>
    <div id="results"></div>
    
    <script>
        function addAgentInput() {
            const container = document.getElementById('agentInputs');
            const div = document.createElement('div');
            div.className = 'agent-input';
            div.innerHTML = '<input type="text" placeholder="Agent ID"><button onclick="this.parentElement.remove()">✗</button>';
            container.appendChild(div);
        }
        
        async function compareAgents() {
            const inputs = document.querySelectorAll('.agent-input input');
            const agentIds = Array.from(inputs)
                .map(i => i.value.trim())
                .filter(id => id.length > 0);
            
            if (agentIds.length === 0) {
                document.getElementById('status').innerHTML = '<p class="error">Please enter at least one agent ID</p>';
                return;
            }
            
            document.getElementById('status').innerHTML = '<p class="loading">⏳ Loading scores for ' + agentIds.length + ' agents...</p>';
            document.getElementById('results').innerHTML = '';
            
            try {
                // Fetch scores for all agents
                const promises = agentIds.map(id => 
                    fetch('/api/scores?agent_id=' + id).then(r => r.json())
                );
                
                const results = await Promise.all(promises);
                
                // Build comparison table
                displayComparison(agentIds, results);
                document.getElementById('status').innerHTML = '<p>✅ Loaded!</p>';
                
            } catch (e) {
                document.getElementById('status').innerHTML = '<p class="error">Error: ' + e.message + '</p>';
            }
        }
        
        function displayComparison(agentIds, results) {
            // Collect all unique validators
            const validators = new Set();
            results.forEach(result => {
                if (result && !result.error) {
                    Object.keys(result).forEach(v => validators.add(v));
                }
            });
            
            const validatorList = Array.from(validators);
            
            // Build HTML table
            let html = '<h2>📊 Score Comparison Matrix</h2>';
            html += '<table><thead><tr>';
            html += '<th>Validator</th>';
            
            // Agent headers
            agentIds.forEach((id, idx) => {
                const name = results[idx]?.agent_name || id.substring(0, 8);
                html += '<th>' + name + '</th>';
            });
            html += '</tr></thead><tbody>';
            
            // Validator rows
            validatorList.forEach(validator => {
                html += '<tr>';
                html += '<td class="validator-col">' + validator + '</td>';
                
                // Scores for each agent
                agentIds.forEach((id, idx) => {
                    const agentData = results[idx];
                    if (agentData && agentData[validator]) {
                        const info = agentData[validator];
                        const score = info.score_pct;
                        
                        let className = 'poor';
                        if (score >= 80) className = 'excellent';
                        else if (score >= 60) className = 'good';
                        else if (score >= 40) className = 'fair';
                        
                        html += '<td class="' + className + '">';
                        html += score + '%<br>';
                        html += '<small>' + info.passed + '/' + info.total + '</small>';
                        html += '</td>';
                    } else {
                        html += '<td>-</td>';
                    }
                });
                
                html += '</tr>';
            });
            
            html += '</tbody></table>';
            
            // Summary statistics
            html += '<h3>📈 Summary</h3>';
            html += '<table><tr>';
            html += '<th>Agent</th><th>Avg Score</th><th>Best Validator</th><th>Worst Validator</th></tr>';
            
            agentIds.forEach((id, idx) => {
                const agentData = results[idx];
                if (agentData && !agentData.error) {
                    const scores = Object.values(agentData).map(v => v.score_pct || 0);
                    const avg = (scores.reduce((a,b) => a+b, 0) / scores.length).toFixed(2);
                    const best = Math.max(...scores).toFixed(2);
                    const worst = Math.min(...scores).toFixed(2);
                    
                    html += '<tr>';
                    html += '<td>' + (agentData.agent_name || id.substring(0, 8)) + '</td>';
                    html += '<td>' + avg + '%</td>';
                    html += '<td>' + best + '%</td>';
                    html += '<td>' + worst + '%</td>';
                    html += '</tr>';
                }
            });
            
            html += '</table>';
            
            document.getElementById('results').innerHTML = html;
        }
        
        // Auto-load on page load
        window.onload = () => compareAgents();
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
    
    def serve_comparison(self, agent_ids):
        """Serve comparison for multiple agents"""
        results = []
        for agent_id in agent_ids:
            if agent_id.strip():
                scores = self.extractor.get_scores(agent_id.strip())
                results.append(scores)
        
        self.send_json(results, 200)
    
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
    PORT = 8001  # Different port to avoid conflict
    
    print("="*70)
    print("🚀 RIDGES MULTI-AGENT COMPARISON DASHBOARD")
    print("="*70)
    print(f"\nServer starting on port {PORT}...")
    print(f"\n📊 Dashboard URL: http://localhost:{PORT}")
    print(f"🌐 Or visit:      http://YOUR_SERVER_IP:{PORT}")
    print("\nCompare multiple agents' scores across validators!")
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
