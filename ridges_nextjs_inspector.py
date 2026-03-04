#!/usr/bin/env python3
"""
Ridges.AI Next.js Inspector
Inspects Next.js data patterns and WebSocket connections
"""

import requests
import re
import json
from bs4 import BeautifulSoup

class NextJSInspector:
    def __init__(self):
        self.base_url = "https://www.ridges.ai"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        }
    
    def fetch_explore_page(self):
        """Fetch and parse the explore page"""
        print("🌐 Fetching explore page...")
        response = requests.get(f"{self.base_url}/explore", headers=self.headers)
        return response.text
    
    def find_nextjs_build_id(self, html: str):
        """Extract Next.js build ID from HTML"""
        print("\n🔍 Looking for Next.js build ID...")
        
        # Look for buildId in script tags
        patterns = [
            r'"buildId":"([^"]+)"',
            r'buildId:\s*"([^"]+)"',
            r'BUILD_ID["\s:=]+([a-zA-Z0-9_-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                build_id = match.group(1)
                print(f"  ✓ Found Build ID: {build_id}")
                return build_id
        
        print("  ✗ Build ID not found")
        return None
    
    def find_nextjs_data_endpoints(self, html: str, build_id: str = None):
        """Find Next.js data endpoints"""
        print("\n🔍 Looking for Next.js data endpoints...")
        
        # Look for _next/data patterns
        next_data_pattern = r'/_next/data/([^/]+)/([^"\']+)'
        matches = re.findall(next_data_pattern, html)
        
        if matches:
            print(f"  ✓ Found {len(matches)} _next/data references")
            for build, path in matches[:5]:
                print(f"    - /_next/data/{build}/{path}")
            return matches
        
        if build_id:
            # Try common paths with build ID
            test_paths = [
                f"/_next/data/{build_id}/explore.json",
                f"/_next/data/{build_id}/index.json",
                f"/_next/data/{build_id}/agents.json",
            ]
            print(f"\n  Testing common paths with build ID {build_id}...")
            for path in test_paths:
                url = f"{self.base_url}{path}"
                try:
                    resp = requests.get(url, headers=self.headers, timeout=5)
                    if resp.status_code == 200:
                        print(f"    ✓ {path} - WORKS!")
                        return [(build_id, path.split('/')[-1])]
                except:
                    pass
        
        print("  ✗ No _next/data endpoints found")
        return []
    
    def extract_embedded_data(self, html: str):
        """Extract data embedded in __NEXT_DATA__ or other script tags"""
        print("\n🔍 Looking for embedded data in page...")
        
        # Look for __NEXT_DATA__
        next_data_pattern = r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>'
        match = re.search(next_data_pattern, html, re.DOTALL)
        
        if match:
            try:
                data = json.loads(match.group(1))
                print("  ✓ Found __NEXT_DATA__!")
                
                # Navigate the structure
                if 'props' in data:
                    props = data['props']
                    if 'pageProps' in props:
                        page_props = props['pageProps']
                        print(f"\n  📦 pageProps keys: {list(page_props.keys())}")
                        
                        # Save the full data
                        with open('/root/120_new/affine/ridges_next_data.json', 'w') as f:
                            json.dump(data, f, indent=2)
                        print("  💾 Saved full data to ridges_next_data.json")
                        
                        return page_props
                        
            except json.JSONDecodeError as e:
                print(f"  ✗ Failed to parse __NEXT_DATA__: {e}")
        else:
            print("  ✗ __NEXT_DATA__ not found")
        
        return None
    
    def find_websocket_urls(self, html: str):
        """Find WebSocket connection URLs"""
        print("\n🔍 Looking for WebSocket connections...")
        
        patterns = [
            r'wss?://[^"\'\s]+',
            r'WebSocket\(["\']([^"\']+)',
            r'socket\.io["\'\s]*[,:]',
            r'pusher["\'\s]*[,:]',
        ]
        
        findings = []
        for pattern in patterns:
            matches = re.findall(pattern, html)
            if matches:
                findings.extend(matches)
        
        if findings:
            print(f"  ✓ Found {len(findings)} WebSocket references:")
            for ws in set(findings):
                print(f"    - {ws}")
        else:
            print("  ✗ No WebSocket URLs found in HTML")
        
        return findings
    
    def analyze_api_references(self, html: str):
        """Look for any API-related references"""
        print("\n🔍 Looking for API references...")
        
        # Look for common API-related strings
        api_indicators = [
            'NEXT_PUBLIC_API',
            'API_URL',
            'apiUrl',
            'baseURL',
            'endpoint',
            '/api/',
        ]
        
        findings = {}
        for indicator in api_indicators:
            if indicator in html:
                # Get context around the indicator
                idx = html.find(indicator)
                context = html[max(0, idx-100):min(len(html), idx+200)]
                findings[indicator] = context
        
        if findings:
            print(f"  ✓ Found {len(findings)} API indicators:")
            for key, context in list(findings.items())[:3]:
                # Clean up context
                clean = re.sub(r'\s+', ' ', context)
                print(f"    {key}: ...{clean[:100]}...")
        else:
            print("  ✗ No obvious API indicators found")
        
        return findings
    
    def check_vercel_functions(self):
        """Check for Vercel serverless functions"""
        print("\n🔍 Checking for Vercel serverless functions...")
        
        function_paths = [
            '/api/agents',
            '/api/validators',
            '/api/network',
            '/api/leaderboard',
            '/api/trpc/agents',  # tRPC pattern
        ]
        
        for path in function_paths:
            url = f"{self.base_url}{path}"
            try:
                resp = requests.get(url, headers=self.headers, timeout=5)
                if resp.status_code == 200:
                    print(f"  ✓ {path} - STATUS 200")
                elif resp.status_code != 404:
                    print(f"  ? {path} - STATUS {resp.status_code}")
            except:
                pass


def main():
    print("="*70)
    print("RIDGES.AI NEXT.JS INSPECTOR")
    print("="*70)
    
    inspector = NextJSInspector()
    
    # Fetch page
    html = inspector.fetch_explore_page()
    print(f"✓ Page fetched ({len(html)} bytes)")
    
    # Find build ID
    build_id = inspector.find_nextjs_build_id(html)
    
    # Find Next.js data endpoints
    data_endpoints = inspector.find_nextjs_data_endpoints(html, build_id)
    
    # Extract embedded data
    page_data = inspector.extract_embedded_data(html)
    
    # Find WebSocket URLs
    websocket_urls = inspector.find_websocket_urls(html)
    
    # Analyze API references
    api_refs = inspector.analyze_api_references(html)
    
    # Check Vercel functions
    inspector.check_vercel_functions()
    
    # Summary
    print("\n" + "="*70)
    print("FINDINGS SUMMARY")
    print("="*70)
    
    summary = {
        "build_id": build_id,
        "next_data_endpoints": len(data_endpoints),
        "websocket_urls": len(websocket_urls),
        "api_references": len(api_refs),
        "embedded_data_found": page_data is not None
    }
    
    print(json.dumps(summary, indent=2))
    
    if page_data:
        print("\n💡 TIP: Check ridges_next_data.json for the full embedded data structure")
        print("   This contains all the data loaded on the explore page!")
    
    print("\n" + "="*70)
    print("RECOMMENDATIONS:")
    print("="*70)
    print("1. If embedded data found: Parse ridges_next_data.json for structure")
    print("2. Use browser DevTools Network tab while interacting with the page")
    print("3. Look for XHR/Fetch requests when clicking on agents")
    print("4. Check if they update data via polling or WebSocket")
    print("="*70)


if __name__ == "__main__":
    main()
