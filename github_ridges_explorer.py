#!/usr/bin/env python3
"""
GitHub Ridges Repo Explorer
Finds actual API endpoints from their repositories
"""

import requests
import json
import re

class GitHubExplorer:
    def __init__(self):
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Python-Script"
        }
        
    def explore_ridges_repos(self):
        """Explore Ridges AI GitHub organization"""
        print("="*70)
        print("🔍 EXPLORING RIDGES AI GITHUB ORGANIZATION")
        print("="*70 + "\n")
        
        # Get org repos
        org_url = "https://api.github.com/orgs/ridgesai/repos"
        
        try:
            print(f"Fetching repos from: {org_url}")
            response = requests.get(org_url, headers=self.headers)
            repos = response.json()
            
            print(f"✓ Found {len(repos)} repositories\n")
            
            for repo in repos:
                name = repo.get('name')
                desc = repo.get('description', 'No description')
                url = repo.get('html_url')
                print(f"📦 {name}")
                print(f"   {desc}")
                print(f"   {url}\n")
            
            return repos
            
        except Exception as e:
            print(f"✗ Error: {e}")
            return []
    
    def search_for_api_files(self, repo_name="ridges"):
        """Search for API-related files in a repo"""
        print("="*70)
        print(f"🔍 SEARCHING FOR API FILES IN '{repo_name}' REPO")
        print("="*70 + "\n")
        
        # Search for common API file patterns
        patterns = [
            "api",
            "routes",
            "endpoints",
            "server",
            "backend",
        ]
        
        for pattern in patterns:
            search_url = f"https://api.github.com/search/code?q={pattern}+in:path+repo:ridgesai/{repo_name}"
            
            try:
                response = requests.get(search_url, headers=self.headers)
                if response.status_code == 200:
                    results = response.json()
                    items = results.get('items', [])
                    
                    if items:
                        print(f"\n📁 Found {len(items)} files matching '{pattern}':")
                        for item in items[:5]:  # Limit output
                            print(f"   - {item['path']}")
                            print(f"     {item['html_url']}")
                            
            except Exception as e:
                print(f"✗ Error searching for '{pattern}': {e}")
    
    def get_repo_readme(self, repo_name):
        """Get README for hints about API"""
        print("="*70)
        print(f"📖 CHECKING README: {repo_name}")
        print("="*70 + "\n")
        
        readme_url = f"https://api.github.com/repos/ridgesai/{repo_name}/readme"
        
        try:
            response = requests.get(readme_url, headers=self.headers)
            if response.status_code == 200:
                readme_data = response.json()
                # Content is base64 encoded
                import base64
                content = base64.b64decode(readme_data['content']).decode('utf-8')
                
                # Look for API mentions
                api_mentions = []
                for line in content.split('\n'):
                    if any(keyword in line.lower() for keyword in ['api', 'endpoint', 'url', 'http', 'fetch']):
                        api_mentions.append(line.strip())
                
                if api_mentions:
                    print("✓ Found API-related lines in README:\n")
                    for mention in api_mentions[:15]:  # Limit
                        if mention:
                            print(f"   {mention}")
                else:
                    print("✗ No obvious API mentions in README")
                    
        except Exception as e:
            print(f"✗ Error: {e}")
    
    def check_cave_dashboard(self):
        """Check the cave dashboard project specifically"""
        print("\n" + "="*70)
        print("🏔️  CHECKING 'CAVE' DASHBOARD PROJECT")
        print("="*70 + "\n")
        
        # Get file tree
        tree_url = "https://api.github.com/repos/ridgesai/cave/git/trees/main?recursive=1"
        
        try:
            response = requests.get(tree_url, headers=self.headers)
            if response.status_code == 200:
                tree = response.json()
                files = tree.get('tree', [])
                
                print(f"✓ Found {len(files)} files in cave repo\n")
                
                # Look for interesting files
                api_files = [f for f in files if any(keyword in f['path'].lower() 
                             for keyword in ['api', 'fetch', 'request', 'client', 'endpoint'])]
                
                if api_files:
                    print(f"📁 Found {len(api_files)} potentially relevant files:\n")
                    for f in api_files[:20]:
                        print(f"   {f['path']}")
                        print(f"     https://github.com/ridgesai/cave/blob/main/{f['path']}")
                        
                return api_files
                
        except Exception as e:
            print(f"✗ Error: {e}")
            return []


def main():
    print("="*70)
    print("RIDGES AI GITHUB REPOSITORY EXPLORER")
    print("="*70 + "\n")
    
    explorer = GitHubExplorer()
    
    # Get all repos
    repos = explorer.explore_ridges_repos()
    
    # Check specific repos for API info
    interesting_repos = ['ridges', 'cave', 'ridges-api']
    
    for repo_name in interesting_repos:
        if any(r['name'] == repo_name for r in repos):
            print(f"\n{'='*70}")
            print(f"Analyzing: {repo_name}")
            print(f"{'='*70}")
            
            explorer.get_repo_readme(repo_name)
            
            if repo_name == 'cave':
                explorer.check_cave_dashboard()
    
    print("\n" + "="*70)
    print("💡 NEXT STEPS")
    print("="*70)
    print("""
1. Visit the repos directly and search their code:
   - https://github.com/ridgesai/cave
   - https://github.com/ridgesai/ridges
   
2. Look for:
   - API client code
   - Configuration files with URLs
   - Database queries that show data structure
   
3. Try browser DevTools approach:
   - Open ridges.ai/explore in browser
   - F12 → Network tab → Filter XHR
   - Refresh page and note all API calls
   
4. Join their Discord/community and ask about API access
    """)


if __name__ == "__main__":
    main()
