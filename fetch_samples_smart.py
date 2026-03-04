#!/usr/bin/env python3
"""
Smart Affine Sample Fetcher via Tor with IP rotation.
- Checks if sample already exists with good score (skip if > threshold)
- Only saves new samples if score > threshold
- Edit the CONFIG section below with your parameters.
"""

import asyncio
import json
import os
from pathlib import Path
import aiohttp
from aiohttp_socks import ProxyConnector

# ============================================================================
# CONFIGURATION - EDIT THESE VALUES
# ============================================================================

MINER_UID = 22
ENV = "LGC-v2"
TASK_IDS = [80539747, 112974723, 334300549, 185372517, 42106699, 34585069, 275220173, 50797455, 52107344, 362991919, 257752704, 66886659, 143181415, 4667435, 258650092, 298056589, 179142830, 213856849, 106779954, 199554419, 149043712, 80058209, 219119170, 63209347, 103183140, 147398181, 82756779, 228778443, 198243674, 149279148, 104709792, 274952545, 184584995, 363462821, 323800229, 173241895, 42381577, 198222961, 262744082, 198472177, 114300482, 359869443, 28942086, 88166343, 182181769, 220928746, 26653804, 338617102, 76983919, 168458162, 478798208, 453258721, 452833315, 470836870, 543326118, 252607115, 462317196, 164818958, 181447985, 159459186, 509394341, 536445350, 434755275, 503972348, 347552304, 355971989, 440619670, 349082972, 562553272, 505208122, 490462912, 101578595, 142096484, 69901989, 149366631, 206533064, 264933002, 448045615, 136222768, 292026802, 546217825, 368959810, 471095174, 153735208, 595383641, 346896712, 184710476, 28300269, 45348302, 152440431, 191490241, 228739173, 437236646, 204793895, 140468008, 569804843, 38685342, 55750961, 484713426, 456396851, 88350912, 377132672, 406682371, 568225860, 573853445, 161297126, 304150534, 273055308, 480256527, 539357714, 235458172, 25733058, 461129507, 458619523, 15672196, 350291564, 314783597, 495173069, 463013525, 302459606, 459822117, 71740421, 476736743, 390022393, 294658361, 534533529, 441556111, 313493616, 533428658, 87903538, 335761732, 143998661, 117720455, 557016488, 221738344, 2762185, 92127052, 597709725, 572339377, 251953298, 227365666, 462438403, 428703844, 259660453, 154862243, 574126248, 495759246, 150950160, 56884401, 407270962, 557864932, 351965510, 519839111, 285688233, 305759819, 295347211, 530964107, 55674891, 258070799, 52503474, 394012224, 338919426, 58439812, 234085989, 209782023, 547653582, 307720110, 27349969, 414586418, 529246386, 79838468, 175256837, 401975687, 181597448, 432947145, 145214889, 436879211, 100870926, 561698223, 565066482, 146750712, 93641793, 473703106, 476132289, 92691200, 198303548, 436683592, 312591371, 559088525, 528087953, 437026208, 429422789, 381390373, 504112997, 405149259, 386811788, 96711469, 324780367, 118700208, 529153625]  # Add your task IDs here
OUTPUT_DIR = "/root/120_new/affine/datasets_training/datasets_LGC"  # Where to save JSON files
SCORE_THRESHOLD = 0.9  # Only save samples with score > this value

DEBUG = True  # Set to False to disable verbose output
SAVE_ERRORS = False  # Set to True to save error files (makes repo dirty)
AUTO_RESTART_TOR_ON_403 = True  # Restart Tor if IP gets blocked
MAX_CONSECUTIVE_FAILS = 1  # Restart Tor after N consecutive 403 failures

# ============================================================================
# END CONFIGURATION
# ============================================================================

TOR_PROXY = "socks5://127.0.0.1:9050"
API_BASE_URL = "https://api.affine.io/api/v1"


def check_existing_sample(output_dir, task_id, threshold):
    """
    Check if sample exists and has good score.
    Returns: (exists, score, should_skip)
    """
    sample_file = Path(output_dir) / f"{task_id}.json"
    
    if not sample_file.exists():
        return False, None, False
    
    try:
        with open(sample_file, 'r') as f:
            data = json.load(f)
            score = data.get("score")
            
            if score is not None and score > threshold:
                # Good sample exists, skip
                return True, score, True
            else:
                # Sample exists but score is low or missing
                return True, score, False
    except Exception as e:
        if DEBUG:
            print(f"  [DEBUG] Error reading existing file: {e}")
        return True, None, False


async def get_current_ip(session):
    """Get current IP address through Tor"""
    try:
        async with session.get("https://api.ipify.org?format=json", timeout=10) as resp:
            if resp.status == 200:
                data = await resp.json()
                return data.get("ip", "unknown")
    except Exception:
        pass
    return "unknown"


async def restart_tor():
    """Restart Tor service to get new IP"""
    import subprocess
    try:
        if DEBUG:
            print("  [DEBUG] Restarting Tor service...")
        subprocess.run(["systemctl", "restart", "tor@default"], check=True, capture_output=True)
        await asyncio.sleep(5)  # Wait for Tor to start
        return True
    except Exception as e:
        if DEBUG:
            print(f"  [DEBUG] Failed to restart Tor: {e}")
        return False


async def rotate_tor_ip():
    """Attempt to rotate Tor IP (requires control port access)"""
    try:
        import stem
        from stem import Signal
        from stem.control import Controller
        
        with Controller.from_port(port=9051) as controller:
            controller.authenticate()
            controller.signal(Signal.NEWNYM)
            await asyncio.sleep(2)
            return True
    except Exception:
        # Control port not accessible, continue with same circuit
        return False


async def fetch_sample(session, uid, env, task_id):
    """Fetch a single sample from the API"""
    url = f"{API_BASE_URL}/samples/uid/{uid}/{env}/{task_id}"
    
    if DEBUG:
        print(f"  [DEBUG] URL: {url}")
    
    try:
        async with session.get(url, timeout=30) as resp:
            if DEBUG:
                print(f"  [DEBUG] Response status: {resp.status}")
            
            if resp.status == 200:
                data = await resp.json()
                if DEBUG:
                    print(f"  [DEBUG] Response data keys: {list(data.keys())}")
                return {"success": True, "data": data}
            else:
                text = await resp.text()
                if DEBUG:
                    print(f"  [DEBUG] Error response: {text[:200]}")
                return {"success": False, "status": resp.status, "error": text[:200]}
    except asyncio.TimeoutError:
        if DEBUG:
            print(f"  [DEBUG] Request timed out")
        return {"success": False, "error": "Timeout"}
    except Exception as e:
        if DEBUG:
            print(f"  [DEBUG] Exception: {type(e).__name__}: {str(e)}")
        return {"success": False, "error": str(e)}


async def main():
    """Main execution"""
    print("=" * 60)
    print("Smart Affine Sample Fetcher via Tor")
    print("=" * 60)
    print(f"\nConfiguration:")
    print(f"  Miner UID: {MINER_UID}")
    print(f"  Environment: {ENV}")
    print(f"  Task IDs: {len(TASK_IDS)} tasks")
    print(f"  Output Directory: {OUTPUT_DIR}")
    print(f"  Score Threshold: {SCORE_THRESHOLD}")
    print(f"  Tor Proxy: {TOR_PROXY}")
    print()
    
    # Create output directory
    output_path = Path(OUTPUT_DIR)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Counters
    success_count = 0
    fail_count = 0
    skipped_count = 0
    below_threshold_count = 0
    consecutive_fails = 0
    
    # Setup Tor connection
    connector = ProxyConnector.from_url(TOR_PROXY)
    
    async with aiohttp.ClientSession(connector=connector) as session:
        # Check current IP
        print("Checking Tor connection...")
        current_ip = await get_current_ip(session)
        print(f"  ✓ Connected via Tor IP: {current_ip}\n")
        
        for i, task_id in enumerate(TASK_IDS, 1):
            print(f"[{i}/{len(TASK_IDS)}] Task {task_id}...")
            
            # Check if sample already exists with good score
            exists, existing_score, should_skip = check_existing_sample(OUTPUT_DIR, task_id, SCORE_THRESHOLD)
            
            if should_skip:
                print(f"  ⏭️  SKIP: Already exists with good score ({existing_score:.4f} > {SCORE_THRESHOLD})")
                skipped_count += 1
                print()
                continue
            
            if exists:
                print(f"  📝 EXISTS but score is low ({existing_score}) - fetching new sample...")
            else:
                print(f"  🆕 NEW task - fetching...")
            
            # Rotate IP every request (best effort)
            if await rotate_tor_ip():
                print("  ✓ Rotated Tor circuit")
            
            # Fetch sample
            result = await fetch_sample(session, MINER_UID, ENV, task_id)
            
            # Check if IP is blocked (403) - RESTART IMMEDIATELY
            if not result["success"] and result.get("status") == 403:
                consecutive_fails += 1
                print(f"  ❌ IP BLOCKED (403)! Getting new IP... (fail #{consecutive_fails})")
                
                # Restart Tor immediately
                await restart_tor()
                
                # Recreate session with new connector
                await session.close()
                connector = ProxyConnector.from_url(TOR_PROXY)
                session = aiohttp.ClientSession(connector=connector)
                
                new_ip = await get_current_ip(session)
                print(f"  ✓ New IP: {new_ip}")
                
                # RETRY the same task with new IP
                print(f"  🔄 Retrying task {task_id} with new IP...")
                result = await fetch_sample(session, MINER_UID, ENV, task_id)
            
            if result["success"]:
                new_score = result["data"].get("score")
                
                # Check if new score is above threshold
                if new_score is not None and new_score > SCORE_THRESHOLD:
                    # Save to file
                    output_file = output_path / f"{task_id}.json"
                    
                    if DEBUG:
                        print(f"  [DEBUG] Saving to: {output_file}")
                    
                    with open(output_file, 'w') as f:
                        json.dump(result["data"], f, indent=2)
                    
                    print(f"  ✅ SUCCESS! Score: {new_score:.4f} > {SCORE_THRESHOLD}")
                    print(f"  💾 Saved: {output_file}")
                    success_count += 1
                    consecutive_fails = 0  # Reset on success
                else:
                    print(f"  ⚠️  Fetched but score too low: {new_score} ≤ {SCORE_THRESHOLD}")
                    print(f"  ❌ NOT SAVED (below threshold)")
                    below_threshold_count += 1
                    
                    # Don't save low score samples (keeps repo clean)
                    if DEBUG and SAVE_ERRORS:
                        low_score_file = output_path / f"{task_id}.low_score.json"
                        with open(low_score_file, 'w') as f:
                            json.dump(result["data"], f, indent=2)
                        print(f"  [DEBUG] Low score sample saved to: {low_score_file}")
                    
                    consecutive_fails = 0  # Not a fetch error
            else:
                print(f"  ✗ Failed: {result.get('error', 'Unknown error')}")
                if "status" in result:
                    print(f"    HTTP {result['status']}")
                    # Check if it's a 403 (blocked) - this is critical!
                    if result['status'] == 403:
                        consecutive_fails += 1
                        print(f"  ⚠️  IP BLOCKED! Will restart Tor on next request...")
                    else:
                        # Other errors (404, 500, etc) don't need IP change
                        consecutive_fails = 0
                else:
                    # Network errors, timeouts, etc - don't trigger restart
                    consecutive_fails = 0
                
                # Don't save error files (keeps repo clean)
                if DEBUG and SAVE_ERRORS:
                    error_file = output_path / f"{task_id}.error.json"
                    with open(error_file, 'w') as f:
                        json.dump(result, f, indent=2)
                    print(f"  [DEBUG] Error saved to: {error_file}")
                
                fail_count += 1
            
            print()
            
            # Small delay between requests
            await asyncio.sleep(1)
    
        # Summary
        print("=" * 60)
        print("Summary:")
        print(f"  ✅ Saved (score > {SCORE_THRESHOLD}): {success_count}")
        print(f"  ⏭️  Skipped (already good): {skipped_count}")
        print(f"  ⚠️  Below threshold: {below_threshold_count}")
        print(f"  ✗ Failed: {fail_count}")
        print(f"  Total tasks: {len(TASK_IDS)}")
        print(f"\nResults saved to: {OUTPUT_DIR}")
        print("=" * 60)


if __name__ == "__main__":
    # Check Tor is running
    if not os.path.exists("/var/run/tor/tor.pid"):
        print("⚠️  WARNING: Tor doesn't appear to be running!")
        print("Start it with: sudo systemctl start tor")
        print()
    
    asyncio.run(main())

