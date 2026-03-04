#!/usr/bin/env python3
"""
Ridges.AI Deep Inspector
Analyzes the actual page structure and JavaScript bundles
"""

import requests
import re
import json
from bs4 import BeautifulSoup
from urllib.parse import urljoin

class DeepInspector:
    def __init__(self):
        self.base_url = "https://www.ridges.ai"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        }
    
    def analyze_page_structure(self):
        """Deep analysis of page structure"""
        print("🌐 Fetching and parsing explore page...")
        response = requests.get(f"{self.base_url}/explore", headers=self.headers)
        html = response.text
        soup = BeautifulSoup(html, 'html.parser')
        
        print(f"✓ Page fetched ({len(html)} bytes)\n")
        
        # Find all script tags
        print("="*70)
        print("📜 ANALYZING SCRIPT TAGS")
        print("="*70)
        
        scripts = soup.find_all('script')
        print(f"Found {len(scripts)} script tags\n")
        
        script_urls = []
        inline_scripts = []
        
        for i, script in enumerate(scripts):
            if script.get('src'):
                url = urljoin(self.base_url, script['src'])
                script_urls.append(url)
                print(f"{i+1}. External: {url}")
            else:
                content = script.string or ''
                if len(content) > 100:
                    inline_scripts.append(content)
                    print(f"{i+1}. Inline: {len(content)} chars")
                    
                    # Look for interesting patterns in inline scripts
                    if 'fetch' in content.lower() or 'api' in content.lower():
                        print(f"   ⚠️  Contains 'fetch' or 'api' keywords!")
        
        # Analyze inline scripts for API calls
        print("\n" + "="*70)
        print("🔍 ANALYZING INLINE SCRIPTS FOR API PATTERNS")
        print("="*70)
        
        api_patterns_found = []
        for script_content in inline_scripts:
            # Look for URL patterns
            urls = re.findall(r'https?://[^\s\'"<>]+', script_content)
            if urls:
                api_patterns_found.extend(urls)
                
            # Look for fetch calls
            fetches = re.findall(r'fetch\s*\(\s*[\'"`]([^\'"]+)', script_content)
            if fetches:
                api_patterns_found.extend(fetches)
                
            # Look for variable assignments that might be URLs
            url_vars = re.findall(r'(?:apiUrl|baseUrl|endpoint)\s*[=:]\s*[\'"`]([^\'"]+)', script_content, re.IGNORECASE)
            if url_vars:
                api_patterns_found.extend(url_vars)
        
        if api_patterns_found:
            print(f"\n✓ Found {len(api_patterns_found)} potential API URLs/endpoints:")
            for url in set(api_patterns_found):
                print(f"  - {url}")
        else:
            print("\n✗ No obvious API patterns in inline scripts")
        
        # Download and analyze external scripts
        print("\n" + "="*70)
        print("📥 ANALYZING EXTERNAL SCRIPT FILES")
        print("="*70)
        
        print(f"\nWill analyze {min(3, len(script_urls))} script files (limited for speed)...\n")
        
        all_api_endpoints = set()
        
        for url in script_urls[:3]:  # Limit to first 3 scripts
            try:
                print(f"Fetching: {url}")
                resp = requests.get(url, headers=self.headers, timeout=10)
                content = resp.text
                print(f"  Size: {len(content)} bytes")
                
                # Look for API endpoints in the script
                endpoints = self.extract_endpoints_from_js(content)
                if endpoints:
                    print(f"  ✓ Found {len(endpoints)} potential endpoints")
                    for ep in list(endpoints)[:5]:
                        print(f"    - {ep}")
                    all_api_endpoints.update(endpoints)
                
            except Exception as e:
                print(f"  ✗ Error: {e}")
        
        # Look for meta tags and other data
        print("\n" + "="*70)
        print("🔍 ANALYZING META TAGS AND DATA ATTRIBUTES")
        print("="*70)
        
        # Check for data attributes
        elements_with_data = soup.find_all(attrs={"data-api": True}) + \
                            soup.find_all(attrs={"data-url": True}) + \
                            soup.find_all(attrs={"data-endpoint": True})
        
        if elements_with_data:
            print(f"\n✓ Found {len(elements_with_data)} elements with data attributes")
            for elem in elements_with_data[:5]:
                print(f"  {elem.name}: {elem.attrs}")
        else:
            print("\n✗ No elements with data-api/data-url/data-endpoint attributes")
        
        # Check specific divs that might have React props
        print("\n" + "="*70)
        print("🔍 CHECKING FOR REACT/VUE APP ROOT DATA")
        print("="*70)
        
        app_roots = soup.find_all(['div', 'main'], id=True)
        if app_roots:
            print(f"\n✓ Found {len(app_roots)} potential app root elements:")
            for root in app_roots[:5]:
                print(f"  <{root.name} id='{root.get('id')}'>")
                if root.get('data-props'):
                    print(f"    Has data-props!")
        
        # Save findings
        findings = {
            "script_urls": script_urls,
            "api_patterns": list(api_patterns_found),
            "all_endpoints": list(all_api_endpoints),
            "total_scripts": len(scripts),
            "inline_scripts": len(inline_scripts)
        }
        
        with open('/root/120_new/affine/ridges_deep_analysis.json', 'w') as f:
            json.dump(findings, f, indent=2)
        
        print("\n💾 Saved findings to ridges_deep_analysis.json")
        
        return findings
    
    def extract_endpoints_from_js(self, js_content: str):
        """Extract API endpoints from JavaScript content"""
        endpoints = set()
        
        # Look for URL patterns
        patterns = [
            r'[\'"`](/api/[^\'"` ]+)[\'"`]',
            r'[\'"`](https?://[^\'"` ]+)[\'"`]',
            r'endpoint\s*:\s*[\'"`]([^\'"]+)',
            r'url\s*:\s*[\'"`]([^\'"]+)',
            r'fetch\s*\(\s*[\'"`]([^\'"]+)',
            r'axios\.[a-z]+\s*\(\s*[\'"`]([^\'"]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, js_content)
            endpoints.update(matches)
        
        return endpoints
    
    def test_discovered_endpoints(self, endpoints):
        """Test the endpoints we discovered"""
        print("\n" + "="*70)
        print("🧪 TESTING DISCOVERED ENDPOINTS")
        print("="*70)
        
        working_endpoints = []
        
        for endpoint in endpoints:
            # Make it a full URL if it's relative
            if endpoint.startswith('/'):
                url = f"{self.base_url}{endpoint}"
            elif not endpoint.startswith('http'):
                continue  # Skip invalid URLs
            else:
                url = endpoint
            
            try:
                print(f"\nTesting: {url}")
                resp = requests.get(url, headers=self.headers, timeout=5)
                print(f"  Status: {resp.status_code}")
                
                if resp.status_code == 200:
                    print(f"  ✓ SUCCESS!")
                    try:
                        data = resp.json()
                        print(f"  📦 JSON response with keys: {list(data.keys())[:10]}")
                        working_endpoints.append({"url": url, "data": data})
                    except:
                        print(f"  📄 Non-JSON response ({len(resp.text)} bytes)")
                        
            except Exception as e:
                print(f"  ✗ Error: {e}")
        
        return working_endpoints


def main():
    print("="*70)
    print("RIDGES.AI DEEP INSPECTOR")
    print("="*70 + "\n")
    
    inspector = DeepInspector()
    
    # Deep analysis
    findings = inspector.analyze_page_structure()
    
    # Test any discovered endpoints
    all_endpoints = findings.get('all_endpoints', []) + findings.get('api_patterns', [])
    unique_endpoints = list(set(all_endpoints))[:10]  # Test up to 10 unique endpoints
    
    if unique_endpoints:
        print(f"\n📊 Testing {len(unique_endpoints)} unique endpoints...")
        working = inspector.test_discovered_endpoints(unique_endpoints)
        
        if working:
            print("\n" + "="*70)
            print(f"✅ FOUND {len(working)} WORKING ENDPOINTS!")
            print("="*70)
            for item in working:
                print(f"\n{item['url']}")
    
    print("\n" + "="*70)
    print("FINAL RECOMMENDATIONS")
    print("="*70)
    print("""
If no APIs found through static analysis:

1. Use Browser DevTools:
   - Open ridges.ai/explore in Chrome/Firefox
   - Open DevTools (F12) → Network tab
   - Filter by 'Fetch/XHR'
   - Interact with the page (click agents, refresh)
   - Note all API calls made

2. Check for WebSocket:
   - In Network tab, filter by 'WS'
   - Look for wss:// connections
   - They might be using real-time updates

3. Check Taostats:
   - They mentioned taostats.io integration
   - Visit taostats.io/subnets/62
   - Look for their API docs

4. Reverse engineer from source:
   - Check their GitHub if public
   - Or use browser to inspect React components
    """)
    print("="*70)


if __name__ == "__main__":
    main()
