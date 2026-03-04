#!/usr/bin/env python3
"""
Ridges.AI Per-Validator Score Web Dashboard
Simple Flask web interface to view per-validator scores
"""

from flask import Flask, render_template_string, request, jsonify
from ridges_dashboard import RidgesDashboard
import json

app = Flask(__name__)
dashboard = RidgesDashboard()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Ridges.AI Per-Validator Score Dashboard</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        h1 {
            color: #333;
            text-align: center;
        }
        .search-box {
            margin: 20px 0;
            text-align: center;
        }
        .search-box input {
            width: 400px;
            padding: 10px;
            font-size: 16px;
            border: 2px solid #ddd;
            border-radius: 4px;
        }
        .search-box button {
            padding: 10px 20px;
            font-size: 16px;
            background-color: #4CAF50;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
        }
        .search-box button:hover {
            background-color: #45a049;
        }
        .loading {
            text-align: center;
            font-size: 18px;
            color: #666;
            display: none;
        }
        .error {
            background-color: #ffebee;
            color: #c62828;
            padding: 15px;
            border-radius: 4px;
            margin: 20px 0;
            display: none;
        }
        .results {
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            display: none;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #4CAF50;
            color: white;
        }
        tr:hover {
            background-color: #f5f5f5;
        }
        .score-excellent { color: #4CAF50; font-weight: bold; }
        .score-good { color: #8BC34A; }
        .score-fair { color: #FFC107; }
        .score-poor { color: #F44336; }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }
        .stat-card {
            background-color: #f9f9f9;
            padding: 15px;
            border-radius: 4px;
            border-left: 4px solid #4CAF50;
        }
        .stat-title {
            font-size: 14px;
            color: #666;
            margin-bottom: 5px;
        }
        .stat-value {
            font-size: 24px;
            font-weight: bold;
            color: #333;
        }
    </style>
</head>
<body>
    <h1>🎯 Ridges.AI Per-Validator Score Dashboard</h1>
    
    <div class="search-box">
        <input type="text" id="agentId" placeholder="Enter Agent ID (UUID)" value="">
        <button onclick="loadScores()">View Scores</button>
    </div>
    
    <div class="loading" id="loading">⏳ Loading scores...</div>
    <div class="error" id="error"></div>
    
    <div class="results" id="results">
        <h2>Agent: <span id="agentIdDisplay"></span></h2>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-title">Total Validators</div>
                <div class="stat-value" id="totalValidators">-</div>
            </div>
            <div class="stat-card">
                <div class="stat-title">Overall Score</div>
                <div class="stat-value" id="overallScore">-</div>
            </div>
            <div class="stat-card">
                <div class="stat-title">Best Validator Score</div>
                <div class="stat-value" id="bestScore">-</div>
            </div>
            <div class="stat-card">
                <div class="stat-title">Score Variance</div>
                <div class="stat-value" id="variance">-</div>
            </div>
        </div>
        
        <h3>📊 Per-Validator Breakdown</h3>
        <table id="scoresTable">
            <thead>
                <tr>
                    <th>Validator</th>
                    <th>Evaluations</th>
                    <th>Problems Passed</th>
                    <th>Score</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody id="scoresBody">
            </tbody>
        </table>
    </div>
    
    <script>
        async function loadScores() {
            const agentId = document.getElementById('agentId').value.trim();
            
            if (!agentId) {
                showError('Please enter an Agent ID');
                return;
            }
            
            hideAll();
            document.getElementById('loading').style.display = 'block';
            
            try {
                const response = await fetch(`/api/scores/${agentId}`);
                const data = await response.json();
                
                if (data.error) {
                    showError(data.error);
                    return;
                }
                
                displayResults(agentId, data);
            } catch (error) {
                showError('Failed to load scores: ' + error.message);
            }
        }
        
        function displayResults(agentId, data) {
            hideAll();
            
            document.getElementById('agentIdDisplay').textContent = agentId;
            document.getElementById('totalValidators').textContent = data.total_validators;
            document.getElementById('overallScore').textContent = (data.overall_avg * 100).toFixed(2) + '%';
            document.getElementById('bestScore').textContent = (data.best_score * 100).toFixed(2) + '%';
            document.getElementById('variance').textContent = (data.variance * 100).toFixed(2) + '%';
            
            const tbody = document.getElementById('scoresBody');
            tbody.innerHTML = '';
            
            for (const [validator, info] of Object.entries(data.validators)) {
                const row = tbody.insertRow();
                
                const score = info.score * 100;
                let scoreClass = 'score-poor';
                let status = '✗ Poor';
                
                if (score >= 80) {
                    scoreClass = 'score-excellent';
                    status = '✅ Excellent';
                } else if (score >= 60) {
                    scoreClass = 'score-good';
                    status = '✓ Good';
                } else if (score >= 40) {
                    scoreClass = 'score-fair';
                    status = '~ Fair';
                }
                
                row.innerHTML = `
                    <td>${validator}</td>
                    <td>${info.evaluations}</td>
                    <td>${info.problems_passed}/${info.problems_total}</td>
                    <td class="${scoreClass}">${score.toFixed(2)}%</td>
                    <td>${status}</td>
                `;
            }
            
            document.getElementById('results').style.display = 'block';
        }
        
        function showError(message) {
            hideAll();
            const errorDiv = document.getElementById('error');
            errorDiv.textContent = message;
            errorDiv.style.display = 'block';
        }
        
        function hideAll() {
            document.getElementById('loading').style.display = 'none';
            document.getElementById('error').style.display = 'none';
            document.getElementById('results').style.display = 'none';
        }
        
        // Allow Enter key to submit
        document.getElementById('agentId').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                loadScores();
            }
        });
        
        // Load default agent on page load
        window.onload = function() {
            const defaultAgent = '4d25cfec-24ce-41ff-9744-1f73a1d02cc1';
            document.getElementById('agentId').value = defaultAgent;
            loadScores();
        };
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/scores/<agent_id>')
def get_scores(agent_id):
    try:
        scores_by_validator = dashboard.extractor.get_scores_by_validator(agent_id)
        
        if not scores_by_validator:
            return jsonify({'error': 'No score data available for this agent'}), 404
        
        # Calculate statistics
        scores = [v['overall_score'] for v in scores_by_validator.values()]
        
        result = {
            'agent_id': agent_id,
            'total_validators': len(scores_by_validator),
            'overall_avg': sum(scores) / len(scores) if scores else 0,
            'best_score': max(scores) if scores else 0,
            'worst_score': min(scores) if scores else 0,
            'variance': max(scores) - min(scores) if scores else 0,
            'validators': {
                validator: {
                    'score': data['overall_score'],
                    'evaluations': len(data['evaluations']),
                    'problems_passed': data['passed_problems'],
                    'problems_total': data['total_problems']
                }
                for validator, data in scores_by_validator.items()
            }
        }
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*80)
    print("🌐 RIDGES.AI PER-VALIDATOR SCORE WEB DASHBOARD")
    print("="*80)
    print("\nStarting server...")
    print("Open your browser to: http://localhost:5000")
    print("\nPress Ctrl+C to stop")
    print("="*80 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
