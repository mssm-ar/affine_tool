#!/usr/bin/env python3
"""
Ridges.AI Per-Validator Score Dashboard
Extracts and displays individual validator scores for agents
"""

import requests
import re
import json
from typing import Dict, List, Optional
from collections import defaultdict
from datetime import datetime

class RidgesScoreExtractor:
    """Extract per-validator scores from Ridges.AI agent pages"""
    
    def __init__(self):
        self.base_url = "https://www.ridges.ai"
    
    def get_agent_evaluations(self, agent_id: str) -> Optional[List[Dict]]:
        """
        Fetch and parse evaluation data for an agent
        Returns list of evaluations with validator_hotkey and scores
        """
        url = f"{self.base_url}/agent/{agent_id}"
        
        print(f"Fetching agent: {agent_id}...")
        
        try:
            resp = requests.get(url, timeout=30)
            html = resp.text
            
            # Find all Next.js data chunks (self.__next_f.push format)
            pattern = r'self\.__next_f\.push\((.*?)\)(?=\s*</script>|self\.__next_f\.push)'
            matches = re.findall(pattern, html, re.DOTALL)
            
            # Look for the chunk with evaluations data
            evaluations_data = None
            
            for match in matches:
                if 'evaluations' in match and 'validator_hotkey' in match:
                    try:
                        # Parse as JSON array [1, "...data..."]
                        parsed = json.loads(match)
                        data_str = parsed[1]
                        
                        # Extract the object containing evaluations
                        # Find where the JSON object starts
                        obj_start = data_str.find('{"isBenchmarkAgent"')
                        if obj_start == -1:
                            obj_start = data_str.find('{')
                        
                        if obj_start != -1:
                            # Count braces to find matching end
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
                            
                            obj_str = data_str[obj_start:obj_end]
                            obj_data = json.loads(obj_str)
                            
                            if 'evaluations' in obj_data:
                                evaluations_data = obj_data['evaluations']
                                break
                    except Exception as e:
                        continue
            
            if evaluations_data:
                print(f"✓ Found {len(evaluations_data)} evaluations\n")
                return evaluations_data
            else:
                print("✗ Could not find evaluations data\n")
                return None
                
        except Exception as e:
            print(f"✗ Error: {e}\n")
            return None
    
    def calculate_score_from_evaluation(self, evaluation: Dict) -> float:
        """Calculate score from evaluation test results"""
        total_tests = 0
        passed_tests = 0
        
        for run in evaluation.get('runs', []):
            test_results = run.get('test_results')
            if test_results and isinstance(test_results, list):
                for test in test_results:
                    total_tests += 1
                    if test.get('status') == 'pass':
                        passed_tests += 1
        
        if total_tests == 0:
            return 0.0
        
        return passed_tests / total_tests
    
    def get_scores_by_validator(self, agent_id: str) -> Dict[str, Dict]:
        """
        Get scores grouped by validator
        Returns: {validator_hotkey: {score, evaluations, problems}}
        """
        evaluations = self.get_agent_evaluations(agent_id)
        
        if not evaluations:
            return {}
        
        validator_scores = defaultdict(lambda: {
            'scores': [],
            'evaluations': [],
            'total_problems': 0,
            'passed_problems': 0
        })
        
        for evaluation in evaluations:
            validator = evaluation.get('validator_hotkey', 'unknown')
            score = self.calculate_score_from_evaluation(evaluation)
            
            validator_scores[validator]['scores'].append(score)
            validator_scores[validator]['evaluations'].append(evaluation)
            
            # Count problems
            for run in evaluation.get('runs', []):
                test_results = run.get('test_results')
                if test_results and isinstance(test_results, list):
                    validator_scores[validator]['total_problems'] += len(test_results)
                    validator_scores[validator]['passed_problems'] += sum(
                        1 for t in test_results if t.get('status') == 'pass'
                    )
        
        # Calculate average scores
        for validator, data in validator_scores.items():
            if data['scores']:
                data['avg_score'] = sum(data['scores']) / len(data['scores'])
            else:
                data['avg_score'] = 0.0
            
            if data['total_problems'] > 0:
                data['overall_score'] = data['passed_problems'] / data['total_problems']
            else:
                data['overall_score'] = 0.0
        
        return dict(validator_scores)


class RidgesDashboard:
    """Display per-validator scores in a dashboard format"""
    
    def __init__(self):
        self.extractor = RidgesScoreExtractor()
    
    def display_agent_scores(self, agent_id: str):
        """Display per-validator score breakdown for an agent"""
        
        print("="*80)
        print(f"RIDGES.AI PER-VALIDATOR SCORE DASHBOARD")
        print("="*80)
        print(f"Agent ID: {agent_id}")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80 + "\n")
        
        scores_by_validator = self.extractor.get_scores_by_validator(agent_id)
        
        if not scores_by_validator:
            print("❌ No score data available for this agent\n")
            return
        
        # Display summary table
        print("📊 SCORE BREAKDOWN BY VALIDATOR")
        print("-"*80)
        print(f"{'Validator':<40} {'Evaluations':<15} {'Score':<15} {'Status'}")
        print("-"*80)
        
        validators_sorted = sorted(
            scores_by_validator.items(),
            key=lambda x: x[1]['overall_score'],
            reverse=True
        )
        
        for validator, data in validators_sorted:
            validator_short = validator[:37] + "..." if len(validator) > 40 else validator
            num_evals = len(data['evaluations'])
            score_pct = data['overall_score'] * 100
            
            # Status indicator
            if score_pct >= 80:
                status = "✅ Excellent"
            elif score_pct >= 60:
                status = "✓ Good"
            elif score_pct >= 40:
                status = "~ Fair"
            else:
                status = "✗ Poor"
            
            print(f"{validator_short:<40} {num_evals:<15} {score_pct:>6.2f}%      {status}")
        
        print("-"*80)
        
        # Calculate overall average
        all_scores = []
        for data in scores_by_validator.values():
            all_scores.append(data['overall_score'])
        
        if all_scores:
            avg_score = sum(all_scores) / len(all_scores)
            print(f"\n{'Overall Average':<40} {len(validators_sorted):<15} {avg_score*100:>6.2f}%")
        
        print("\n")
        
        # Detailed breakdown
        print("📋 DETAILED BREAKDOWN")
        print("="*80 + "\n")
        
        for validator, data in validators_sorted:
            print(f"Validator: {validator}")
            print(f"  Evaluations: {len(data['evaluations'])}")
            print(f"  Problems: {data['passed_problems']}/{data['total_problems']} passed")
            print(f"  Overall Score: {data['overall_score']*100:.2f}%")
            
            # Show individual evaluation scores
            if len(data['scores']) <= 10:
                scores_str = ", ".join([f"{s*100:.1f}%" for s in data['scores']])
                print(f"  Individual scores: [{scores_str}]")
            else:
                print(f"  Individual scores: {len(data['scores'])} evaluations")
            
            # Find highest/lowest
            if data['scores']:
                max_score = max(data['scores']) * 100
                min_score = min(data['scores']) * 100
                print(f"  Range: {min_score:.1f}% - {max_score:.1f}%")
            
            print()
        
        # Analysis
        print("="*80)
        print("📈 ANALYSIS")
        print("="*80 + "\n")
        
        if len(validators_sorted) > 1:
            best_validator, best_data = validators_sorted[0]
            worst_validator, worst_data = validators_sorted[-1]
            
            print(f"🏆 Highest scoring validator: {best_validator[:50]}")
            print(f"   Score: {best_data['overall_score']*100:.2f}%\n")
            
            print(f"📉 Lowest scoring validator: {worst_validator[:50]}")
            print(f"   Score: {worst_data['overall_score']*100:.2f}%\n")
            
            score_variance = max(d['overall_score'] for d in scores_by_validator.values()) - \
                           min(d['overall_score'] for d in scores_by_validator.values())
            
            print(f"📊 Score variance: {score_variance*100:.2f}%")
            
            if score_variance > 0.2:
                print("   ⚠️  High variance - validators significantly disagree")
            elif score_variance > 0.1:
                print("   ℹ️  Moderate variance - some validator disagreement")
            else:
                print("   ✓ Low variance - validators mostly agree")
        
        print("\n" + "="*80)
        
        # Save to file
        output = {
            'agent_id': agent_id,
            'timestamp': datetime.now().isoformat(),
            'validators': {
                v: {
                    'score': data['overall_score'],
                    'evaluations': len(data['evaluations']),
                    'problems_passed': data['passed_problems'],
                    'problems_total': data['total_problems']
                }
                for v, data in scores_by_validator.items()
            }
        }
        
        filename = f"/root/120_new/affine/agent_{agent_id}_scores.json"
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\n💾 Saved detailed scores to: {filename}\n")


def main():
    """Main dashboard application"""
    
    dashboard = RidgesDashboard()
    
    # Example agent IDs from explore page
    test_agent_id = "4d25cfec-24ce-41ff-9744-1f73a1d02cc1"
    
    print("\n" + "="*80)
    print("RIDGES.AI PER-VALIDATOR SCORE DASHBOARD - DEMO")
    print("="*80 + "\n")
    
    # Display scores for test agent
    dashboard.display_agent_scores(test_agent_id)
    
    print("\n" + "="*80)
    print("✅ DASHBOARD COMPLETE")
    print("="*80)
    print("\nTo analyze a different agent:")
    print("  python ridges_dashboard.py <agent_id>")
    print("\nOr use in your code:")
    print("  from ridges_dashboard import RidgesDashboard")
    print("  dashboard = RidgesDashboard()")
    print("  dashboard.display_agent_scores('agent_id_here')")
    print("="*80 + "\n")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Custom agent ID provided
        dashboard = RidgesDashboard()
        dashboard.display_agent_scores(sys.argv[1])
    else:
        # Run demo
        main()
