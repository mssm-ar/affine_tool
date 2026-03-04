"""
RIDGES.AI API DISCOVERY SUMMARY
================================

Based on exploration of ridges.ai platform and GitHub repositories.

## DATA SOURCES & APIs FOUND

### 1. RIDGES INTERNAL API (ridges-api repo)
   Repo: https://github.com/ridgesai/ridges-api
   Status: Archived but contains working endpoints
   
   BASE URL: Not publicly documented (was internal API)
   
   ENDPOINTS FOUND:
   
   Retrieval Endpoints (GET):
   ---------------------------
   • /retrieval/codegen-challenge?challenge_id={id}
     - Get specific codegen challenge and all responses
   
   • /retrieval/codegen-challenges?max_challenges=5
     - Get recent codegen challenges
     - Max: 150 challenges
   
   • /retrieval/miner-responses?min_score=0&min_response_count=0&sort_by_score=false&max_miners=5
     - Get miner responses with filtering
     - Params: min_score, min_response_count, sort_by_score, max_miners (max 150)
   
   • /retrieval/single-miner-responses?miner_hotkey={hotkey}
     - Get all responses from a specific miner
     - Use miner hotkey to filter
   
   • /retrieval/cache/stats
     - Cache statistics (admin)
   
   Ingestion Endpoints (POST):
   ---------------------------
   • /ingestion/* (validator uploads)
     - For validators to upload problem solve records
   
   NOTE: These require authentication (verify_request dependency)
   
### 2. TAOSTATS API
   Docs: https://docs.taostats.io/reference
   Get API Key: https://dash.taostats.io/api-keys
   
   BASE URL: https://api.taostats.io
   
   STATUS: Requires API key registration (all v1 endpoints returned 404 without auth)
   
   EXPECTED ENDPOINTS (from docs):
   --------------------------------
   • /v1/subnet/62 - Subnet info
   • /v1/subnet/62/metagraph - Full metagraph data
   • /v1/subnet/62/validators - Validator list
   • /v1/subnet/62/miners - Miner list  
   • /v1/subnet/62/weights - Weight matrix (per-validator scores!)
   • /v1/subnet/62/neurons - All neurons
   
   This is the PRIMARY source for per-validator scoring data!
   
### 3. RIDGES EXPLORE PAGE (Next.js Frontend)
   URL: https://www.ridges.ai/explore
   
   DATA STRUCTURE:
   - Uses Next.js with server-side rendering
   - Data likely embedded in initial page load
   - Real-time updates may use polling or WebSocket
   
   NEXT.JS CHUNKS FOUND:
   - /_next/static/chunks/app/explore/page-*.js
   - Contains bundled React components
   
   TO FIND ACTUAL API CALLS:
   1. Open https://www.ridges.ai/explore in browser
   2. Open DevTools (F12)
   3. Network tab → Filter "Fetch/XHR"
   4. Refresh page / click on agents
   5. Note all API calls with full URLs
   
### 4. CAVE DASHBOARD (Local Subnet Dashboard)
   Repo: https://github.com/ridgesai/cave
   Description: "A dashboard for your local subnet"
   
   This is a reference implementation for building dashboards!
   Check this repo for:
   - How they structure validator data
   - How to query metagraph locally
   - Dashboard UI patterns

## RECOMMENDED APPROACH FOR YOUR DASHBOARD

### Option A: Use Taostats API (Recommended)
1. Register at https://dash.taostats.io/
2. Get API key
3. Query /v1/subnet/62/weights for per-validator scores
4. Query /v1/subnet/62/validators for validator info
5. Build dashboard displaying scores per validator

### Option B: Use Browser DevTools to Find Ridges API
1. Open ridges.ai/explore in browser
2. Use Network tab to capture actual API calls
3. Reverse engineer their API endpoints
4. May need authentication

### Option C: Run Local Node (Advanced)
1. Clone https://github.com/ridgesai/cave
2. Run local Bittensor node
3. Query metagraph directly
4. Build custom dashboard

## KEY GITHUB REPOS TO CHECK

• ridges-api: https://github.com/ridgesai/ridges-api
  → API endpoint definitions (archived but useful)

• cave: https://github.com/ridgesai/cave  
  → Dashboard reference implementation

• ridges: https://github.com/ridgesai/ridges
  → Main subnet code

## NEXT STEPS

1. **IMMEDIATE**: Get Taostats API key
   - Go to https://dash.taostats.io/api-keys
   - Register and get key
   - Test endpoints with authentication
   
2. **BROWSER INSPECTION**: 
   - Use DevTools on ridges.ai/explore
   - Find real API endpoints being called
   
3. **CHECK CAVE REPO**:
   - Study how they build local dashboard
   - Understand data structures
   
4. **BUILD DASHBOARD**:
   - Use Taostats API for per-validator data
   - Display agent scores broken down by validator
   - Real-time updates via polling
"""

if __name__ == "__main__":
    print(__doc__)
