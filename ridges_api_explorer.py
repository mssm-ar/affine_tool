#!/usr/bin/env python3
"""
Ridges.AI API Explorer
Discovers API endpoints and data structures used by the Ridges.AI platform
"""

import requests
import json
from typing import Dict, Any, List
import time

class RidgesAPIExplorer:
    def __init__(self):
        self.base_url = "https://www.ridges.ai"
        self.api_base = "https://api.ridges.ai"  # Common pattern
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Referer": "https://www.ridges.ai/explore"
        }
        
    def test_endpoint(self, url: str) -> Dict[str, Any]:
        """Test if an endpoint exists and return response"""
        try:
            print(f"Testing: {url}")
            response = requests.get(url, headers=self.headers, timeout=10)
            print(f"  Status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print(f"  ✓ JSON response received ({len(str(data))} chars)")
                    return {"success": True, "data": data, "url": url}
                except:
                    print(f"  ✓ Response received (non-JSON)")
                    return {"success": True, "data": response.text[:500], "url": url}
            else:
                print(f"  ✗ Failed")
                return {"success": False, "status": response.status_code, "url": url}
                
        except Exception as e:
            print(f"  ✗ Error: {e}")
            return {"success": False, "error": str(e), "url": url}
    
    def explore_common_endpoints(self) -> List[Dict[str, Any]]:
        """Try common API endpoint patterns"""
        
        endpoints_to_test = [
            # Main API endpoints
            f"{self.api_base}/agents",
            f"{self.api_base}/validators",
            f"{self.api_base}/screeners",
            f"{self.api_base}/leaderboard",
            f"{self.api_base}/network",
            f"{self.api_base}/stats",
            
            # Web endpoints that might return JSON
            f"{self.base_url}/api/agents",
            f"{self.base_url}/api/validators",
            f"{self.base_url}/api/leaderboard",
            f"{self.base_url}/api/network",
            f"{self.base_url}/api/stats",
            f"{self.base_url}/api/screeners",
            f"{self.base_url}/api/queue",
            
            # Possible v1 API
            f"{self.base_url}/api/v1/agents",
            f"{self.base_url}/api/v1/validators",
            f"{self.base_url}/api/v1/network/overview",
            f"{self.base_url}/api/v1/network/status",
            
            # GraphQL possibility
            f"{self.base_url}/graphql",
            f"{self.api_base}/graphql",
            
            # Taostats integration
            "https://taostats.io/api/subnet/62",
            "https://taostats.io/api/validators/62",
        ]
        
        results = []
        for endpoint in endpoints_to_test:
            result = self.test_endpoint(endpoint)
            if result.get("success"):
                results.append(result)
            time.sleep(0.5)  # Be polite
            
        return results
    
    def analyze_page_structure(self):
        """Analyze the main explore page"""
        try:
            print("\n" + "="*60)
            print("Analyzing main page structure...")
            print("="*60)
            
            response = requests.get(f"{self.base_url}/explore", headers=self.headers)
            html = response.text
            
            # Look for API calls or data embedded in the page
            api_patterns = [
                'fetch("',
                'fetch(`',
                "fetch('",
                'axios.get("',
                'axios.get(`',
                "axios.get('",
                '/api/',
                'apiUrl',
                'API_URL',
                'endpoint',
            ]
            
            findings = []
            for pattern in api_patterns:
                if pattern in html:
                    # Find context around the pattern
                    idx = html.find(pattern)
                    context = html[max(0, idx-50):min(len(html), idx+200)]
                    findings.append(f"Found '{pattern}': ...{context}...")
            
            if findings:
                print("\n🔍 Found potential API references in page:")
                for finding in findings[:10]:  # Limit output
                    print(f"  {finding[:150]}")
            else:
                print("\n⚠️  No obvious API patterns found in HTML")
                
        except Exception as e:
            print(f"Error analyzing page: {e}")
    
    def check_specific_agent(self, agent_name: str = "kakav3"):
        """Try to fetch data for a specific agent"""
        print(f"\n" + "="*60)
        print(f"Checking specific agent data: {agent_name}")
        print("="*60)
        
        endpoints = [
            f"{self.base_url}/api/agent/{agent_name}",
            f"{self.base_url}/api/agents/{agent_name}",
            f"{self.api_base}/agent/{agent_name}",
            f"{self.api_base}/agents/{agent_name}",
        ]
        
        for endpoint in endpoints:
            result = self.test_endpoint(endpoint)
            if result.get("success"):
                return result
                
        return None
    
    def save_results(self, results: List[Dict[str, Any]], filename: str = "ridges_api_findings.json"):
        """Save discovered endpoints to file"""
        output = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "successful_endpoints": [r for r in results if r.get("success")],
            "total_tested": len(results),
            "notes": "API endpoints discovered from Ridges.AI platform"
        }
        
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\n💾 Results saved to {filename}")


def main():
    print("="*60)
    print("RIDGES.AI API EXPLORER")
    print("="*60)
    
    explorer = RidgesAPIExplorer()
    
    # Test common endpoints
    print("\n📡 Testing common API endpoints...")
    results = explorer.explore_common_endpoints()
    
    # Analyze page structure
    explorer.analyze_page_structure()
    
    # Check specific agent
    agent_result = explorer.check_specific_agent()
    if agent_result:
        results.append(agent_result)
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    successful = [r for r in results if r.get("success")]
    
    if successful:
        print(f"\n✅ Found {len(successful)} working endpoints:")
        for r in successful:
            print(f"\n  📍 {r['url']}")
            if isinstance(r.get('data'), dict):
                print(f"     Keys: {list(r['data'].keys())[:5]}")
            elif isinstance(r.get('data'), list):
                print(f"     List with {len(r['data'])} items")
    else:
        print("\n⚠️  No working API endpoints found")
        print("   Possible reasons:")
        print("   1. Frontend may use WebSockets for real-time data")
        print("   2. API may require authentication/API keys")
        print("   3. Data may be embedded in the initial page load")
        print("   4. API domain may be different (e.g., data.ridges.ai)")
    
    # Save results
    explorer.save_results(results, "/root/120_new/affine/ridges_api_findings.json")
    
    print("\n" + "="*60)
    print("Next steps:")
    print("1. Check ridges_api_findings.json for detailed results")
    print("2. Use browser DevTools Network tab on ridges.ai/explore")
    print("3. Look for WebSocket connections (wss://)")
    print("4. Check if they use Next.js API routes (_next/data/)")
    print("="*60)


if __name__ == "__main__":
    main()
