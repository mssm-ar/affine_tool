#!/usr/bin/env python3
"""
Taostats API Proper Usage
Based on official docs: https://docs.taostats.io/reference
"""

import requests
import json

class TaostatsAPIClient:
    def __init__(self, api_key=None):
        """
        Initialize Taostats API client
        Get API key from: https://dash.taostats.io/api-keys
        """
        self.base_url = "https://api.taostats.io"
        self.headers = {
            "Accept": "application/json",
        }
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"
        
        self.subnet_id = 62  # Ridges subnet
    
    def test_public_endpoints(self):
        """Test publicly accessible endpoints (no API key needed)"""
        print("="*70)
        print("🔍 TESTING PUBLIC TAOSTATS ENDPOINTS")
        print("="*70 + "\n")
        
        # Common Taostats API patterns from their docs
        endpoints = [
            # V1 API endpoints
            f"/v1/subnet/{self.subnet_id}",
            f"/v1/subnet/{self.subnet_id}/neurons",
            f"/v1/subnet/{self.subnet_id}/validators",
            f"/v1/subnet/{self.subnet_id}/miners",
            f"/v1/subnet/{self.subnet_id}/metagraph",
            f"/v1/subnet/{self.subnet_id}/weights",
            
            # Alternative patterns
            "/v1/subnets",
            f"/v1/subnets/{self.subnet_id}",
            
            # Neuron specific
            f"/v1/neuron/{self.subnet_id}/{{uid}}",
        ]
        
        results = []
        
        for endpoint in endpoints:
            url = f"{self.base_url}{endpoint}"
            
            # Skip template URLs
            if "{{" in url:
                print(f"Template: {url}")
                continue
            
            try:
                print(f"Testing: {url}")
                response = requests.get(url, headers=self.headers, timeout=10)
                print(f"  Status: {response.status_code}")
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        print(f"  ✓ SUCCESS - JSON response")
                        
                        # Show structure
                        if isinstance(data, dict):
                            keys = list(data.keys())[:10]
                            print(f"    Keys: {keys}")
                            
                            # Check for validator-related data
                            if any('validator' in str(k).lower() for k in keys):
                                print("    ⭐ Contains validator data!")
                                
                        elif isinstance(data, list):
                            print(f"    List with {len(data)} items")
                            if data and isinstance(data[0], dict):
                                print(f"    Sample keys: {list(data[0].keys())[:10]}")
                        
                        results.append({
                            "endpoint": endpoint,
                            "url": url,
                            "data": data
                        })
                        
                    except json.JSONDecodeError:
                        print(f"  ✓ Response (non-JSON)")
                        
                elif response.status_code == 401:
                    print(f"  ⚠️  Requires authentication - need API key")
                elif response.status_code == 404:
                    print(f"  ✗ Not found")
                else:
                    print(f"  ✗ Failed: {response.status_code}")
                    
                print()
                
            except Exception as e:
                print(f"  ✗ Error: {e}\n")
        
        return results
    
    def get_validator_scores(self, uid=None):
        """
        Try to get per-validator scoring data
        """
        print("="*70)
        print("🎯 FETCHING VALIDATOR SCORES FOR SUBNET 62")
        print("="*70 + "\n")
        
        # Try different patterns to get validator weights/scores
        patterns = [
            f"/v1/subnet/{self.subnet_id}/weights",
            f"/v1/subnet/{self.subnet_id}/validators",
            f"/v1/subnet/{self.subnet_id}/metagraph",
        ]
        
        for pattern in patterns:
            url = f"{self.base_url}{pattern}"
            
            try:
                print(f"Fetching: {url}")
                response = requests.get(url, headers=self.headers, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"  ✓ Success!")
                    
                    # Save to file for inspection
                    filename = f"/root/120_new/affine/taostats_subnet62_{pattern.split('/')[-1]}.json"
                    with open(filename, 'w') as f:
                        json.dump(data, f, indent=2)
                    
                    print(f"  💾 Saved to: {filename}")
                    return data
                    
                elif response.status_code == 401:
                    print(f"  ⚠️  Requires API key")
                else:
                    print(f"  ✗ Status: {response.status_code}")
                    
            except Exception as e:
                print(f"  ✗ Error: {e}")
            
            print()
        
        return None


def main():
    print("="*70)
    print("TAOSTATS API CLIENT - SUBNET 62 (RIDGES)")
    print("="*70 + "\n")
    
    print("ℹ️  Note: Some endpoints may require an API key")
    print("   Get one at: https://dash.taostats.io/api-keys\n")
    
    # Initialize without API key first (try public endpoints)
    client = TaostatsAPIClient()
    
    # Test public endpoints
    results = client.test_public_endpoints()
    
    # Try to get validator scores
    validator_data = client.get_validator_scores()
    
    # Summary
    print("="*70)
    print("SUMMARY")
    print("="*70)
    
    if results:
        print(f"\n✅ Found {len(results)} working endpoints:\n")
        for r in results:
            print(f"  📍 {r['endpoint']}")
        
        # Save all results
        with open('/root/120_new/affine/taostats_all_results.json', 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n💾 All results saved to: taostats_all_results.json")
        
    else:
        print("\n⚠️  No public endpoints found")
        print("\n📝 You may need to:")
        print("   1. Register at https://dash.taostats.io/")
        print("   2. Get an API key")
        print("   3. Pass it to this script: TaostatsAPIClient(api_key='your_key')")
    
    print("\n" + "="*70)
    print("USEFUL LINKS")
    print("="*70)
    print("• Taostats API Docs: https://docs.taostats.io/reference")
    print("• Get API Key: https://dash.taostats.io/api-keys")
    print("• Subnet 62 Explorer: https://taostats.io/subnets/62")
    print("="*70)


if __name__ == "__main__":
    main()
