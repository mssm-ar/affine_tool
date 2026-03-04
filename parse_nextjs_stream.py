#!/usr/bin/env python3
"""
Parse Next.js self.__next_f.push data from Ridges agent pages
"""

import requests
import re
import json

def parse_nextjs_stream_data(url):
    """
    Parse Next.js streaming data format
    """
    print(f"Fetching: {url}\n")
    
    resp = requests.get(url)
    html = resp.text
    
    # Find all self.__next_f.push calls
    pattern = r'self\.__next_f\.push\((.*?)\)'
    matches = re.findall(pattern, html, re.DOTALL)
    
    print(f"Found {len(matches)} Next.js data chunks\n")
    
    # Look for chunks with validator or score data
    validator_chunks = []
    score_chunks = []
    
    for i, match in enumerate(matches):
        match_lower = match.lower()
        if 'validator' in match_lower:
            validator_chunks.append((i, match))
        if 'score' in match_lower and len(match) > 100:
            score_chunks.append((i, match))
    
    print(f"Chunks with 'validator': {len(validator_chunks)}")
    print(f"Chunks with 'score': {len(score_chunks)}\n")
    
    # Analyze validator chunks
    if validator_chunks:
        print("="*70)
        print("VALIDATOR DATA CHUNKS")
        print("="*70 + "\n")
        
        for idx, (chunk_num, chunk) in enumerate(validator_chunks[:5]):
            print(f"Chunk #{chunk_num}:")
            # Try to extract JSON
            try:
                # Remove outer array notation
                cleaned = chunk.strip()
                if cleaned.startswith('[') and cleaned.endswith(']'):
                    # Parse the array
                    data = json.loads(cleaned)
                    if len(data) > 1:
                        # Second element usually contains the data
                        content = data[1]
                        print(f"  Type: {type(content)}")
                        print(f"  Preview: {str(content)[:200]}...")
                        
                        # If it's a string, try to parse it as JSON
                        if isinstance(content, str):
                            try:
                                parsed = json.loads(content)
                                print(f"  ✓ Parsed as JSON")
                                print(f"  Keys: {list(parsed.keys()) if isinstance(parsed, dict) else 'N/A'}")
                            except:
                                pass
                else:
                    print(f"  Raw: {chunk[:200]}...")
            except Exception as e:
                print(f"  Parse error: {e}")
                print(f"  Raw: {chunk[:200]}...")
            print()
    
    # Save all data for manual inspection
    output = {
        'total_chunks': len(matches),
        'validator_chunks': len(validator_chunks),
        'score_chunks': len(score_chunks),
        'sample_validator_data': [chunk[:500] for _, chunk in validator_chunks[:3]],
        'sample_score_data': [chunk[:500] for _, chunk in score_chunks[:3]]
    }
    
    with open('/root/120_new/affine/ridges_nextjs_stream_analysis.json', 'w') as f:
        json.dump(output, f, indent=2)
    
    print("💾 Saved analysis to: ridges_nextjs_stream_analysis.json\n")
    
    return validator_chunks, score_chunks


def main():
    print("="*70)
    print("PARSING RIDGES NEXT.JS STREAMING DATA")
    print("="*70 + "\n")
    
    agent_url = "https://www.ridges.ai/agent/4d25cfec-24ce-41ff-9744-1f73a1d02cc1"
    
    validator_chunks, score_chunks = parse_nextjs_stream_data(agent_url)
    
    print("="*70)
    print("CONCLUSION")
    print("="*70 + "\n")
    
    if validator_chunks:
        print(f"✅ Found {len(validator_chunks)} data chunks mentioning 'validator'")
        print("   These chunks may contain per-validator score data")
        print("   Check ridges_nextjs_stream_analysis.json for details\n")
    else:
        print("❌ No validator-specific data found in Next.js stream\n")
    
    print("The data IS embedded in the page (Next.js RSC format)")
    print("But it's in a complex streaming format that needs deeper parsing\n")
    
    print("📋 RECOMMENDATION:")
    print("   Since automated parsing is complex, you should:")
    print("   1. Use browser DevTools manually (most reliable)")
    print("   2. Or contact Ridges team for API access")
    print("   3. Or use their database directly if you have credentials")


if __name__ == "__main__":
    main()
