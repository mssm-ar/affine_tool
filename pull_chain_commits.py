#!/usr/bin/env python3
"""
Pull commit history for a miner directly from Bittensor chain.

This queries the on-chain metadata to get the REAL commit history,
not what's shown on HuggingFace (which can be outdated/fake).
"""

import asyncio
import json
import sys
from datetime import datetime
from typing import List, Dict, Any

# Add affine to path
sys.path.insert(0, '/root/120_new/affine')

from affine.utils.subtensor import get_subtensor
from affine.core.setup import NETUID


async def get_chain_commits(uid: int, netuid: int = NETUID) -> List[Dict[str, Any]]:
    """
    Pull commit history for a UID from the chain.
    
    Args:
        uid: Miner UID to query
        netuid: Subnet UID (40 for Affine)
    
    Returns:
        List of commit records with block, timestamp, model info
    """
    print(f"🔗 Connecting to Bittensor chain...")
    sub = await get_subtensor()
    
    print(f"📡 Querying UID {uid} on subnet {netuid}...")
    
    # Get metagraph
    meta = await sub.metagraph(netuid)
    
    if uid >= len(meta.hotkeys):
        raise ValueError(f"UID {uid} does not exist on subnet {netuid}")
    
    hotkey = meta.hotkeys[uid]
    
    print(f"\n{'='*80}")
    print(f"CURRENT STATE FOR UID {uid}")
    print(f"{'='*80}")
    print(f"Hotkey:     {hotkey}")
    print(f"UID:        {uid}")
    
    # Get all revealed commitments
    print(f"\n{'='*80}")
    print(f"COMMITMENT HISTORY")
    print(f"{'='*80}")
    
    commits = await sub.get_all_revealed_commitments(netuid)
    
    if hotkey not in commits:
        print(f"⚠️  No commitments found for UID {uid} (hotkey: {hotkey})")
        return []
    
    # commits[hotkey] is a list of (block, commit_data) tuples
    commit_history = commits[hotkey]
    
    print(f"Found {len(commit_history)} commits for UID {uid}")
    print()
    
    parsed_commits = []
    
    for idx, (block, commit_data) in enumerate(commit_history, 1):
        try:
            data = json.loads(commit_data)
            
            model = data.get("model", "Unknown")
            revision = data.get("revision", "Unknown")
            chute_id = data.get("chute_id", "Unknown")
            
            # Estimate timestamp (12 sec/block on Bittensor)
            # Note: This is approximate
            current_block = await sub.get_current_block()
            blocks_ago = current_block - block
            seconds_ago = blocks_ago * 12
            timestamp = datetime.now().timestamp() - seconds_ago
            timestamp_str = datetime.fromtimestamp(timestamp).isoformat()
            
            commit_record = {
                'index': idx,
                'block': int(block),
                'timestamp': timestamp_str,
                'model': model,
                'revision': revision,
                'chute_id': chute_id,
                'raw_data': data
            }
            
            parsed_commits.append(commit_record)
            
            print(f"{'='*80}")
            print(f"Commit #{idx} (Block {block})")
            print(f"{'='*80}")
            print(f"Time:       {timestamp_str}")
            print(f"Model:      {model}")
            print(f"Revision:   {revision}")
            print(f"Chute ID:   {chute_id}")
            
            # Show other fields if present
            for key, value in data.items():
                if key not in ['model', 'revision', 'chute_id']:
                    print(f"{key.capitalize():12s}{value}")
            print()
            
        except Exception as e:
            print(f"⚠️  Error parsing commit at block {block}: {e}")
    
    return parsed_commits


async def main_async():
    if len(sys.argv) < 2:
        print("Usage: python pull_chain_commits.py <UID> [netuid]")
        print("\nExamples:")
        print("  python pull_chain_commits.py 22")
        print("  python pull_chain_commits.py 54 40")
        print("  python pull_chain_commits.py 170")
        sys.exit(1)
    
    uid = int(sys.argv[1])
    netuid = int(sys.argv[2]) if len(sys.argv) > 2 else NETUID
    
    try:
        commits = await get_chain_commits(uid, netuid)
        
        # Save to file
        output_file = f"uid_{uid}_chain_commits.json"
        with open(output_file, 'w') as f:
            json.dump({
                'uid': uid,
                'netuid': netuid,
                'scan_date': datetime.now().isoformat(),
                'total_commits': len(commits),
                'commits': commits
            }, f, indent=2)
        
        print(f"{'='*80}")
        print(f"✅ Saved {len(commits)} commit records to {output_file}")
        print(f"{'='*80}")
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
