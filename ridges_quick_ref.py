#!/usr/bin/env python3
"""
Quick API Reference for Ridges.AI Dashboard Development
========================================================
"""

print("""
╔═══════════════════════════════════════════════════════════════════════╗
║                    RIDGES.AI API QUICK REFERENCE                      ║
╚═══════════════════════════════════════════════════════════════════════╝

📊 YOUR GOAL: Build dashboard showing agent scores PER VALIDATOR

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 PRIMARY DATA SOURCE: TAOSTATS API

   Register: https://dash.taostats.io/api-keys
   Docs:     https://docs.taostats.io/reference
   
   KEY ENDPOINTS:
   
   ✓ Per-Validator Weights (THIS IS WHAT YOU NEED!)
     GET /v1/subnet/62/weights
     → Returns weight matrix showing scores per validator
   
   ✓ Validator List
     GET /v1/subnet/62/validators
     → Get all validators on subnet 62
   
   ✓ Miner/Agent List
     GET /v1/subnet/62/miners
     → Get all miners (agents)
   
   ✓ Full Metagraph
     GET /v1/subnet/62/metagraph
     → Complete network state

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📦 GITHUB REPOSITORIES TO CHECK

   1. CAVE DASHBOARD (Dashboard Reference)
      https://github.com/ridgesai/cave
      → Shows how to build local subnet dashboard
   
   2. RIDGES-API (API Endpoints)
      https://github.com/ridgesai/ridges-api
      → Has miner response endpoints:
        • /retrieval/miner-responses
        • /retrieval/single-miner-responses?miner_hotkey={key}
   
   3. RIDGES MAIN
      https://github.com/ridgesai/ridges
      → Main subnet implementation

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🛠️ DEVELOPMENT APPROACH

   Step 1: Get Taostats API Access
   --------------------------------
   1. Register at https://dash.taostats.io/
   2. Create API key
   3. Test with: 
      curl -H "Authorization: Bearer YOUR_KEY" \\
           https://api.taostats.io/v1/subnet/62/weights
   
   Step 2: Browser Inspection (Alternative)
   -----------------------------------------
   1. Open https://www.ridges.ai/explore
   2. F12 → Network tab → Filter "Fetch/XHR"
   3. Refresh page
   4. Copy actual API URLs being called
   
   Step 3: Study Cave Repo
   ------------------------
   git clone https://github.com/ridgesai/cave
   cd cave
   # Study how they fetch and display validator data
   
   Step 4: Build Your Dashboard
   -----------------------------
   • Use Taostats API for per-validator scores
   • Display in table/chart format:
     - Rows: Agents/Miners
     - Columns: Validators
     - Cells: Scores from each validator
   • Add real-time polling (every 30-60 seconds)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📋 USEFUL LINKS

   • Ridges Explore:    https://www.ridges.ai/explore
   • Ridges Docs:       https://docs.ridges.ai/
   • Taostats Subnet:   https://taostats.io/subnets/62
   • Taostats API:      https://docs.taostats.io/reference
   • Get API Key:       https://dash.taostats.io/api-keys
   • Cave Dashboard:    https://github.com/ridgesai/cave
   • Ridges API:        https://github.com/ridgesai/ridges-api

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 RECOMMENDATION

   START HERE:
   1. Get Taostats API key (5 minutes)
   2. Test /v1/subnet/62/weights endpoint
   3. Build simple dashboard showing the weight matrix
   
   The weights endpoint contains the per-validator scores you need!

╚═══════════════════════════════════════════════════════════════════════╝
""")
