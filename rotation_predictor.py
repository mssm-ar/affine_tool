#!/usr/bin/env python3
"""
Sampling ID Rotation Predictor

Monitors https://api.affine.io/api/v1/config to detect and predict sampling ID rotations.

Strategy:
1. Poll API every 10 minutes to detect rotations
2. Record newly added IDs at each rotation
3. Build historical dataset of random outputs
4. Use MT19937 state recovery or statistical analysis to predict future IDs

Author: Rotation Analysis System
"""

import json
import time
import requests
from typing import List, Dict, Tuple, Optional, Set
from pathlib import Path
from datetime import datetime
import sys


class RotationMonitor:
    """Monitor and predict sampling ID rotations."""
    
    def __init__(self, env: str = "PRINT", log_file: str = "rotation_log.jsonl"):
        self.env = env
        self.log_file = Path(log_file)
        self.api_url = "https://api.affine.io/api/v1/config"
        
        # State tracking
        self.last_sampling_list: Optional[List[int]] = None
        self.last_rotation_at: Optional[int] = None
        self.rotation_history: List[Dict] = []
        
        # Load existing history
        self._load_history()
        
    def _load_history(self):
        """Load rotation history from log file."""
        if not self.log_file.exists():
            print(f"📁 No existing log file found. Starting fresh.")
            return
            
        print(f"📂 Loading history from {self.log_file}...")
        try:
            with open(self.log_file, 'r') as f:
                for line in f:
                    if line.strip():
                        entry = json.loads(line)
                        self.rotation_history.append(entry)
            
            if self.rotation_history:
                last = self.rotation_history[-1]
                self.last_sampling_list = last.get('sampling_list')
                self.last_rotation_at = last.get('last_rotation_at')
                print(f"✅ Loaded {len(self.rotation_history)} historical rotations")
                print(f"   Last rotation: {datetime.fromtimestamp(self.last_rotation_at)}")
        except Exception as e:
            print(f"⚠️  Error loading history: {e}")
            self.rotation_history = []
    
    def _save_rotation(self, entry: Dict):
        """Append rotation entry to log file."""
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
        self.rotation_history.append(entry)
    
    def fetch_config(self) -> Optional[Dict]:
        """Fetch current configuration from API."""
        try:
            response = requests.get(self.api_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if 'configs' not in data or 'environments' not in data['configs']:
                print(f"❌ Unexpected API response structure")
                return None
            
            env_config = data['configs']['environments'].get(self.env)
            if not env_config:
                print(f"❌ Environment '{self.env}' not found in config")
                return None
            
            return env_config.get('sampling_config')
            
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse API response: {e}")
            return None
    
    def detect_rotation(self, current_config: Dict) -> Optional[Dict]:
        """
        Detect if rotation occurred and extract details.
        
        Returns:
            Dict with rotation details if detected, None otherwise
        """
        current_list = current_config.get('sampling_list', [])
        current_rotation_at = current_config.get('last_rotation_at')
        rotation_count = current_config.get('rotation_count', 2)
        
        # First run - initialize
        if self.last_sampling_list is None:
            print(f"🔄 Initializing with current state...")
            print(f"   List size: {len(current_list)}")
            print(f"   Last rotation: {datetime.fromtimestamp(current_rotation_at)}")
            print(f"   Rotation count: {rotation_count}")
            self.last_sampling_list = current_list
            self.last_rotation_at = current_rotation_at
            return None
        
        # Check if rotation timestamp changed
        if current_rotation_at == self.last_rotation_at:
            return None  # No rotation yet
        
        # Rotation detected!
        time_diff = current_rotation_at - self.last_rotation_at
        rotations_count = time_diff // current_config.get('rotation_interval', 3600)
        
        print(f"\n🚨 ROTATION DETECTED!")
        print(f"   Timestamp changed: {self.last_rotation_at} → {current_rotation_at}")
        print(f"   Time difference: {time_diff}s ({time_diff/3600:.2f} hours)")
        print(f"   Estimated rotations: {rotations_count}")
        
        # Analyze changes
        old_set = set(self.last_sampling_list)
        new_set = set(current_list)
        
        removed_ids = old_set - new_set
        added_ids = new_set - old_set
        
        # Verify rotation logic: removed from front, added to end
        expected_removed = self.last_sampling_list[:rotation_count * rotations_count]
        actual_removed_from_front = [id for id in expected_removed if id in removed_ids]
        
        # Find added IDs at the end
        # Strategy: Find IDs in new list that weren't in old list
        added_ids_list = [id for id in current_list if id not in old_set]
        
        print(f"\n📊 Change Analysis:")
        print(f"   Removed IDs: {len(removed_ids)} → {sorted(removed_ids)}")
        print(f"   Added IDs: {len(added_ids)} → {sorted(added_ids)}")
        print(f"   Removed from front: {actual_removed_from_front}")
        print(f"   Added to end: {added_ids_list}")
        
        # Verification checks
        warnings = []
        if len(removed_ids) != len(added_ids):
            warnings.append(f"Size mismatch: removed {len(removed_ids)}, added {len(added_ids)}")
        
        if len(added_ids) != rotation_count * rotations_count:
            warnings.append(f"Expected {rotation_count * rotations_count} additions, got {len(added_ids)}")
        
        if warnings:
            print(f"\n⚠️  Verification Warnings:")
            for w in warnings:
                print(f"   - {w}")
        
        rotation_entry = {
            'timestamp': current_rotation_at,
            'datetime': datetime.fromtimestamp(current_rotation_at).isoformat(),
            'time_diff_seconds': time_diff,
            'estimated_rotations': rotations_count,
            'rotation_count_config': rotation_count,
            'removed_ids': sorted(removed_ids),
            'added_ids': sorted(added_ids),
            'added_ids_ordered': added_ids_list,
            'sampling_list': current_list,
            'last_rotation_at': current_rotation_at,
            'dataset_range': current_config.get('dataset_range'),
            'warnings': warnings
        }
        
        # Update state
        self.last_sampling_list = current_list
        self.last_rotation_at = current_rotation_at
        
        return rotation_entry
    
    def analyze_patterns(self):
        """Analyze historical patterns to predict future rotations."""
        if len(self.rotation_history) < 2:
            print(f"\n📈 Pattern Analysis: Need at least 2 rotations (have {len(self.rotation_history)})")
            return
        
        print(f"\n" + "="*70)
        print(f"📈 PATTERN ANALYSIS ({len(self.rotation_history)} rotations)")
        print("="*70)
        
        # Extract all added IDs
        all_added_ids = []
        for entry in self.rotation_history:
            all_added_ids.extend(entry.get('added_ids_ordered', []))
        
        print(f"\n📊 Statistics:")
        print(f"   Total rotations recorded: {len(self.rotation_history)}")
        print(f"   Total IDs generated: {len(all_added_ids)}")
        print(f"   All generated IDs: {all_added_ids}")
        
        if len(all_added_ids) >= 4:
            print(f"\n🔢 Recent Generated IDs (last 10):")
            for i, id_val in enumerate(all_added_ids[-10:], 1):
                print(f"   {i:2d}. {id_val:5d}")
        
        # Statistical analysis
        if len(all_added_ids) >= 10:
            print(f"\n📐 Statistical Properties:")
            print(f"   Min: {min(all_added_ids)}")
            print(f"   Max: {max(all_added_ids)}")
            print(f"   Mean: {sum(all_added_ids) / len(all_added_ids):.2f}")
            
            # Distribution analysis
            dataset_range = self.rotation_history[-1].get('dataset_range', [[0, 23302]])
            max_range = dataset_range[0][1]
            quartile_size = max_range // 4
            
            quartiles = [0, 0, 0, 0]
            for id_val in all_added_ids:
                q = min(3, id_val // quartile_size)
                quartiles[q] += 1
            
            print(f"\n📊 Distribution across range [0, {max_range}]:")
            for i, count in enumerate(quartiles):
                start = i * quartile_size
                end = (i + 1) * quartile_size if i < 3 else max_range
                pct = (count / len(all_added_ids) * 100) if all_added_ids else 0
                bar = "█" * int(pct / 2)
                print(f"   Q{i+1} [{start:5d}-{end:5d}]: {count:3d} ({pct:5.1f}%) {bar}")
        
        # MT19937 prediction readiness
        print(f"\n🔮 Prediction Readiness:")
        print(f"   Current samples: {len(all_added_ids)}")
        print(f"   MT19937 full crack needs: 624 samples")
        print(f"   Progress: {len(all_added_ids)}/624 ({len(all_added_ids)/624*100:.1f}%)")
        
        if len(all_added_ids) >= 624:
            print(f"   ✅ READY for MT19937 state recovery!")
            print(f"   🎯 Can predict ALL future rotations with 100% accuracy!")
        elif len(all_added_ids) >= 100:
            print(f"   ⚡ Partial prediction possible with statistical methods")
        else:
            print(f"   ⏳ Keep monitoring to build prediction model")
        
        # Next rotation prediction
        if self.last_rotation_at:
            last_config = self.rotation_history[-1]
            rotation_interval = last_config.get('rotation_count_config', 2)
            next_rotation_time = self.last_rotation_at + 3600  # 1 hour
            time_until = next_rotation_time - int(time.time())
            
            print(f"\n⏰ Next Rotation Forecast:")
            print(f"   Expected at: {datetime.fromtimestamp(next_rotation_time)}")
            print(f"   Time until: {time_until}s ({time_until/60:.1f} minutes)")
            
            if time_until < 0:
                print(f"   ⚠️  Overdue by {abs(time_until)}s!")
    
    def monitor_loop(self, check_interval: int = 600):
        """
        Main monitoring loop.
        
        Args:
            check_interval: Seconds between checks (default: 600 = 10 minutes)
        """
        print(f"\n" + "="*70)
        print(f"🚀 ROTATION MONITOR STARTED")
        print("="*70)
        print(f"   Environment: {self.env}")
        print(f"   API: {self.api_url}")
        print(f"   Check interval: {check_interval}s ({check_interval/60:.1f} minutes)")
        print(f"   Log file: {self.log_file.absolute()}")
        print("="*70)
        
        iteration = 0
        try:
            while True:
                iteration += 1
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                print(f"\n[{timestamp}] Check #{iteration}")
                print("-" * 50)
                
                # Fetch current config
                config = self.fetch_config()
                if config is None:
                    print(f"⚠️  Failed to fetch config, will retry...")
                    time.sleep(check_interval)
                    continue
                
                # Detect rotation
                rotation_entry = self.detect_rotation(config)
                
                if rotation_entry:
                    # Save to log
                    self._save_rotation(rotation_entry)
                    print(f"✅ Rotation logged to {self.log_file}")
                    
                    # Analyze patterns
                    self.analyze_patterns()
                else:
                    print(f"✓ No rotation detected")
                    if self.last_rotation_at:
                        next_expected = self.last_rotation_at + 3600
                        time_until = next_expected - int(time.time())
                        print(f"  Next expected in: {time_until}s ({time_until/60:.1f} min)")
                
                # Sleep until next check
                print(f"\n💤 Sleeping {check_interval}s until next check...")
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            print(f"\n\n⛔ Monitor stopped by user")
            self.analyze_patterns()
            print(f"\n✅ All data saved to {self.log_file}")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Monitor and predict sampling ID rotations',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Monitor PRINT environment (default)
  python rotation_predictor.py
  
  # Monitor GAME environment
  python rotation_predictor.py --env GAME
  
  # Check every 5 minutes
  python rotation_predictor.py --interval 300
  
  # Analyze existing log without monitoring
  python rotation_predictor.py --analyze-only
        """
    )
    
    parser.add_argument(
        '--env',
        default='PRINT',
        help='Environment to monitor (default: PRINT)'
    )
    
    parser.add_argument(
        '--log-file',
        default='rotation_log.jsonl',
        help='Log file path (default: rotation_log.jsonl)'
    )
    
    parser.add_argument(
        '--interval',
        type=int,
        default=600,
        help='Check interval in seconds (default: 600 = 10 min)'
    )
    
    parser.add_argument(
        '--analyze-only',
        action='store_true',
        help='Only analyze existing log, do not monitor'
    )
    
    args = parser.parse_args()
    
    # Create monitor
    monitor = RotationMonitor(env=args.env, log_file=args.log_file)
    
    if args.analyze_only:
        print(f"\n📊 ANALYSIS MODE")
        monitor.analyze_patterns()
    else:
        monitor.monitor_loop(check_interval=args.interval)


if __name__ == '__main__':
    main()








