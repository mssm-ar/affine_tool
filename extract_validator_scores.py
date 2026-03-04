#!/usr/bin/env python3
"""
EXTRACT PER-VALIDATOR SCORES FROM RIDGES.AI PAGES!
Found the data structure - it's embedded in Next.js RSC format
"""

import requests
import re
import json

def extract_evaluation_data(agent_id):
    """
    Extract per-validator evaluation data from agent page
    """
    url = f"https://www.ridges.ai/agent/{agent_id}"
    
    print(f"Fetching agent: {agent_id}\n")
    
    resp = requests.get(url)
    html = resp.text
    
    # Find the chunk with evaluations data
    # Pattern: "evaluations":[{...}]
    pattern = r'"evaluations":\[(.*?)\](?:,"|}'
    
    matches = re.findall(pattern, html, re.DOTALL)
    
    if not matches:
        print("✗ No evaluations data found")
        return None
    
    print(f"✓ Found evaluation data!\n")
    
    # The data is embedded in escaped JSON format
    # Need to unescape it
    full_text = html
    
    # Find the evaluations array more carefully
    eval_start = full_text.find('"evaluations":[')
    if eval_start == -1:
        print("✗ Could not locate evaluations array")
        return None
    
    # Find matching bracket
    bracket_count = 0
    in_array = False
    start_pos = eval_start + len('"evaluations":')
    
    eval_json = ''
    for i in range(start_pos, min(start_pos + 100000, len(full_text))):
        char = full_text[i]
        eval_json += char
        
        if char == '[':
            bracket_count += 1
            in_array = True
        elif char == ']':
            bracket_count -= 1
            if bracket_count == 0 and in_array:
                break
    
    if not eval_json:
        print("✗ Could not extract evaluations array")
        return None
    
    # Now we have the evaluations array as a string, but it's still escaped
    # Try to parse it
    try:
        # Remove escape characters
        cleaned = eval_json.replace('\\\"', '"').replace('\\\\', '\\')
        
        # Try to parse
        evaluations = json.loads(cleaned)
        
        print(f"✅ Successfully parsed {len(evaluations)} evaluations!\n")
        
        # Analyze structure
        print("="*70)
        print("EVALUATION STRUCTURE ANALYSIS")
        print("="*70 + "\n")
        
        for i, eval_data in enumerate(evaluations[:3]):  # Show first 3
            print(f"Evaluation #{i+1}:")
            print(f"  evaluation_id: {eval_data.get('evaluation_id', 'N/A')}")
            print(f"  validator_hotkey: {eval_data.get('validator_hotkey', 'N/A')}")
            print(f"  created_at: {eval_data.get('created_at', 'N/A')}")
            
            # Check for runs/scores
            runs = eval_data.get('runs', [])
            print(f"  runs: {len(runs)} problem runs")
            
            if runs:
                # Check first run
                run = runs[0]
                print(f"    Sample run: {run.get('problem_name', 'N/A')}")
                print(f"    Status: {run.get('status', 'N/A')}")
                
                # Look for score
                test_results = run.get('test_results', [])
                passed = sum(1 for t in test_results if t.get('status') == 'pass')
                total = len(test_results)
                if total > 0:
                    score = passed / total
                    print(f"    Score: {score:.2%} ({passed}/{total} tests passed)")
            
            print()
        
        # Save full data
        output = {
            'agent_id': agent_id,
            'total_evaluations': len(evaluations),
            'evaluations': evaluations
        }
        
        filename = f'/root/120_new/affine/agent_{agent_id}_evaluations.json'
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"💾 Saved full evaluation data to: {filename}\n")
        
        # Summary of validators
        validators = {}
        for eval_data in evaluations:
            v_key = eval_data.get('validator_hotkey', 'unknown')
            if v_key not in validators:
                validators[v_key] = []
            validators[v_key].append(eval_data)
        
        print("="*70)
        print("PER-VALIDATOR BREAKDOWN")
        print("="*70 + "\n")
        
        for validator, evals in validators.items():
            print(f"Validator: {validator}")
            print(f"  Evaluations: {len(evals)}")
            
            # Calculate average score
            total_score = 0
            total_problems = 0
            
            for e in evals:
                for run in e.get('runs', []):
                    test_results = run.get('test_results', [])
                    if test_results:
                        passed = sum(1 for t in test_results if t.get('status') == 'pass')
                        total = len(test_results)
                        total_score += passed
                        total_problems += total
            
            if total_problems > 0:
                avg_score = total_score / total_problems
                print(f"  Average score: {avg_score:.2%}")
            print()
        
        return evaluations
        
    except Exception as e:
        print(f"✗ Error parsing: {e}")
        print(f"  Raw data sample: {eval_json[:500]}...")
        return None


def main():
    print("="*70)
    print("RIDGES.AI PER-VALIDATOR SCORE EXTRACTOR")
    print("="*70 + "\n")
    
    # Test with known agent
    agent_id = "4d25cfec-24ce-41ff-9744-1f73a1d02cc1"
    
    evaluations = extract_evaluation_data(agent_id)
    
    print("="*70)
    print("CONCLUSION")
    print("="*70 + "\n")
    
    if evaluations:
        print("✅ SUCCESS! Per-validator score data CAN be extracted!")
        print("\nThe data includes:")
        print("  - validator_hotkey (which validator)")
        print("  - evaluation_id (specific evaluation)")
        print("  - runs (problem attempts)")
        print("  - test_results (pass/fail per test)")
        print("\n🎯 This is EXACTLY what you need for your dashboard!")
        print("\nYou can now build a dashboard that shows:")
        print("  - Scores per validator")
        print("  - Which validator gave highest/lowest scores")
        print("  - Validator agreement analysis")
    else:
        print("⚠️  Could not extract evaluation data")
        print("   The data exists but parsing is complex")
        print("   May need to manually inspect the JSON structure")


if __name__ == "__main__":
    main()
