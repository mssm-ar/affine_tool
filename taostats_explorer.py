#!/usr/bin/env python3
"""
Taostats API Explorer for Subnet 62 (Ridges)
"""

import requests
import json

class TaostatsExplorer:
    def __init__(self):
        self.base_url = "https://taostats.io"
        self.api_base = "https://api.taostats.io"
        self.subnet_id = 62
        self.headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json"
        }
    
    def test_api_endpoints(self):
        """Test various API endpoint patterns"""
        
        endpoints = [
            # Direct API attempts
            f"{self.api_base}/subnet/{self.subnet_id}",
            f"{self.api_base}/subnets/{self.subnet_id}",
            f"{self.api_base}/v1/subnet/{self.subnet_id}",
            f"{self.api_base}/v1/subnets/{self.subnet_id}",
            f"{self.api_base}/validators/{self.subnet_id}",
            f"{self.api_base}/validators?subnet={self.subnet_id}",
            f"{self.api_base}/miners/{self.subnet_id}",
            f"{self.api_base}/miners?subnet={self.subnet_id}",
            
            # Alternative patterns
            f"{self.base_url}/api/subnet/{self.subnet_id}",
            f"{self.base_url}/api/subnets/{self.subnet_id}",
            f"{self.base_url}/api/validators/{self.subnet_id}",
            f"{self.base_url}/api/miners/{self.subnet_id}",
            
            # General endpoints
            f"{self.api_base}/subnets",
            f"{self.base_url}/api/subnets",
        ]
        
        print("="*70)
        print("🔍 TESTING TAOSTATS API ENDPOINTS")
        print("="*70 + "\n")
        
        working_endpoints = []
        
        for endpoint in endpoints:
            try:
                print(f"Testing: {endpoint}")
                response = requests.get(endpoint, headers=self.headers, timeout=10)
                print(f"  Status: {response.status_code}")
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        print(f"  ✓ JSON response!")
                        
                        # Show structure
                        if isinstance(data, dict):
                            keys = list(data.keys())[:10]
                            print(f"    Keys: {keys}")
                        elif isinstance(data, list):
                            print(f"    List with {len(data)} items")
                            if data:
                                if isinstance(data[0], dict):
                                    print(f"    First item keys: {list(data[0].keys())[:10]}")
                        
                        working_endpoints.append({
                            "url": endpoint,
                            "data": data
                        })
                        
                    except:
                        print(f"  ✓ Response (non-JSON)")
                        
                print()
                
            except Exception as e:
                print(f"  ✗ Error: {e}\n")
        
        return working_endpoints
    
    def save_results(self, results):
        """Save API results"""
        output_file = "/root/120_new/affine/taostats_api_results.json"
        
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"💾 Saved results to {output_file}")
        
        return output_file


def main():
    print("="*70)
    print("TAOSTATS API EXPLORER - SUBNET 62 (RIDGES)")
    print("="*70 + "\n")
    
    explorer = TaostatsExplorer()
    results = explorer.test_api_endpoints()
    
    print("="*70)
    print("SUMMARY")
    print("="*70)
    
    if results:
        print(f"\n✅ Found {len(results)} working endpoints:\n")
        for r in results:
            print(f"  📍 {r['url']}")
        
        # Save results
        output_file = explorer.save_results(results)
        
        print(f"\n💡 Next steps:")
        print(f"   1. Check {output_file} for full data")
        print(f"   2. Look for per-validator scoring data")
        print(f"   3. Check if they have miner scores by validator")
    else:
        print("\n⚠️  No working API endpoints found")
        print("\nAlternative approaches:")
        print("  1. Check Taostats website source code")
        print("  2. Use browser DevTools on taostats.io/subnets/62")
        print("  3. Look for Taostats API documentation")
        print("  4. Check if Ridges has their own database/API")
    
    print("="*70)


if __name__ == "__main__":
    main()
