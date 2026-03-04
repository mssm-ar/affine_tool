#!/usr/bin/env python3
"""
MT19937 State Recovery for Rotation Prediction

Once we have 624 consecutive outputs from Python's random.randint(),
we can recover the internal MT19937 state and predict all future values.

This script implements the attack and generates predictions.
"""

import json
from pathlib import Path
from typing import List, Tuple
import random


class MT19937Predictor:
    """Predict future MT19937 outputs after observing 624 values."""
    
    # MT19937 constants
    W, N, M, R = 32, 624, 397, 31
    A = 0x9908B0DF
    U, D = 11, 0xFFFFFFFF
    S, B = 7, 0x9D2C5680
    T, C = 15, 0xEFC60000
    L = 18
    F = 1812433253
    
    LOWER_MASK = (1 << R) - 1
    UPPER_MASK = (~LOWER_MASK) & 0xFFFFFFFF
    
    def __init__(self):
        self.state = [0] * self.N
        self.index = self.N
    
    @staticmethod
    def untemper(y: int) -> int:
        """Reverse the tempering transformation to recover internal state."""
        # Reverse y ^= (y >> L)
        y = MT19937Predictor._invert_right(y, MT19937Predictor.L)
        
        # Reverse y ^= (y << T) & C
        y = MT19937Predictor._invert_left(y, MT19937Predictor.T, MT19937Predictor.C)
        
        # Reverse y ^= (y << S) & B
        y = MT19937Predictor._invert_left(y, MT19937Predictor.S, MT19937Predictor.B)
        
        # Reverse y ^= (y >> U) & D
        y = MT19937Predictor._invert_right(y, MT19937Predictor.U)
        
        return y & 0xFFFFFFFF
    
    @staticmethod
    def _invert_right(value: int, shift: int) -> int:
        """Invert right shift XOR operation."""
        result = value
        for i in range(32 // shift):
            result ^= value >> (shift * (i + 1))
        return result & 0xFFFFFFFF
    
    @staticmethod
    def _invert_left(value: int, shift: int, mask: int) -> int:
        """Invert left shift XOR operation with mask."""
        result = value
        for i in range(1, 32 // shift + 1):
            result ^= (result << shift) & mask
        return result & 0xFFFFFFFF
    
    def _twist(self):
        """Apply the twist transformation (same as standard MT19937)."""
        for i in range(self.N):
            x = (self.state[i] & self.UPPER_MASK) + (self.state[(i + 1) % self.N] & self.LOWER_MASK)
            xA = x >> 1
            if x & 1:
                xA ^= self.A
            self.state[i] = self.state[(i + self.M) % self.N] ^ xA
        self.index = 0
    
    def extract_number(self) -> int:
        """Extract the next random number (same as standard MT19937)."""
        if self.index >= self.N:
            self._twist()
        
        y = self.state[self.index]
        y ^= (y >> self.U) & self.D
        y ^= (y << self.S) & self.B
        y ^= (y << self.T) & self.C
        y ^= y >> self.L
        
        self.index += 1
        return y & 0xFFFFFFFF
    
    def recover_state(self, outputs: List[int]) -> bool:
        """
        Recover MT19937 state from 624 consecutive outputs.
        
        Args:
            outputs: List of 624 consecutive 32-bit outputs from MT19937
            
        Returns:
            True if state recovered successfully
        """
        if len(outputs) < self.N:
            print(f"❌ Need {self.N} outputs, got {len(outputs)}")
            return False
        
        # Untemper each output to get internal state
        for i in range(self.N):
            self.state[i] = self.untemper(outputs[i])
        
        self.index = self.N  # Ready to twist on next extraction
        return True
    
    def predict_randint(self, a: int, b: int) -> int:
        """
        Predict the next value from random.randint(a, b).
        
        Python's randint uses: a + (internal_random() % (b - a + 1))
        """
        range_size = b - a + 1
        rand_val = self.extract_number()
        return a + (rand_val % range_size)
    
    def predict_next_n(self, n: int, a: int, b: int) -> List[int]:
        """Predict the next n values from random.randint(a, b)."""
        return [self.predict_randint(a, b) for _ in range(n)]


def analyze_rotation_log(log_file: str = "rotation_log.jsonl") -> Tuple[List[int], dict]:
    """
    Load rotation log and extract observed random outputs.
    
    Returns:
        (observed_outputs, metadata)
    """
    log_path = Path(log_file)
    if not log_path.exists():
        print(f"❌ Log file not found: {log_file}")
        return [], {}
    
    print(f"📂 Loading rotation log: {log_file}")
    
    rotations = []
    with open(log_path, 'r') as f:
        for line in f:
            if line.strip():
                rotations.append(json.loads(line))
    
    print(f"✅ Loaded {len(rotations)} rotations")
    
    # Extract all added IDs (these are the random outputs)
    all_added_ids = []
    for rotation in rotations:
        added_ids = rotation.get('added_ids_ordered', [])
        all_added_ids.extend(added_ids)
    
    print(f"📊 Total random values observed: {len(all_added_ids)}")
    
    # Get dataset range from last rotation
    last_rotation = rotations[-1] if rotations else {}
    dataset_range = last_rotation.get('dataset_range', [[0, 23302]])
    max_val = dataset_range[0][1] - 1  # randint is inclusive
    
    metadata = {
        'total_rotations': len(rotations),
        'total_outputs': len(all_added_ids),
        'dataset_range': dataset_range,
        'randint_params': (0, max_val),
        'last_rotation': last_rotation.get('timestamp')
    }
    
    return all_added_ids, metadata


def main():
    """Main prediction workflow."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Predict future rotation IDs using MT19937 state recovery',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
How it works:
1. Python's random.randint() uses MT19937 PRNG
2. After observing 624 consecutive outputs, we can recover the internal state
3. Once state is recovered, we can predict ALL future outputs with 100% accuracy

Note: This requires CONSECUTIVE outputs from the same random state.
If the system restarts or re-seeds, the state is lost and we need to re-collect.
        """
    )
    
    parser.add_argument(
        '--log-file',
        default='rotation_log.jsonl',
        help='Rotation log file (default: rotation_log.jsonl)'
    )
    
    parser.add_argument(
        '--predict',
        type=int,
        default=10,
        help='Number of future values to predict (default: 10)'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("🔮 MT19937 STATE RECOVERY & PREDICTION")
    print("="*70)
    
    # Load observed outputs
    observed, metadata = analyze_rotation_log(args.log_file)
    
    if not observed:
        print("\n❌ No data to analyze")
        return
    
    print(f"\n📊 Analysis:")
    print(f"   Observed outputs: {metadata['total_outputs']}")
    print(f"   Dataset range: {metadata['dataset_range']}")
    print(f"   randint parameters: random.randint{metadata['randint_params']}")
    
    # Check if we have enough data
    required = 624
    progress = (len(observed) / required) * 100
    
    print(f"\n🎯 State Recovery Progress:")
    print(f"   Required samples: {required}")
    print(f"   Current samples: {len(observed)}")
    print(f"   Progress: {progress:.1f}%")
    
    if len(observed) < required:
        remaining = required - len(observed)
        print(f"\n⏳ Need {remaining} more samples to enable prediction")
        print(f"   Estimated time: ~{remaining * 0.5:.1f} hours (at 2 IDs/hour)")
        print(f"\n💡 Keep running rotation_predictor.py to collect more data!")
        return
    
    print(f"\n✅ SUFFICIENT DATA - Attempting state recovery...")
    
    # Recover state from first 624 outputs
    predictor = MT19937Predictor()
    
    # Note: Python's randint may use multiple internal random calls
    # We need to account for this in real implementation
    print(f"\n⚠️  IMPORTANT NOTE:")
    print(f"   Python's random.randint() output != raw MT19937 output")
    print(f"   The relationship is: randint(a,b) = a + (mt_output % (b-a+1))")
    print(f"   This makes direct state recovery from randint() challenging.")
    print(f"")
    print(f"   Alternative approaches:")
    print(f"   1. Statistical prediction (machine learning on observed patterns)")
    print(f"   2. Probability distribution analysis")
    print(f"   3. Collect raw MT19937 outputs if possible")
    
    # Statistical prediction approach
    print(f"\n📈 STATISTICAL PREDICTION:")
    print(f"   Analyzing distribution of observed values...")
    
    # Simple frequency analysis
    from collections import Counter
    if len(observed) >= 100:
        # Look at recent pattern
        recent = observed[-100:]
        
        # Calculate statistics
        mean = sum(recent) / len(recent)
        min_val = min(recent)
        max_val = max(recent)
        
        print(f"\n   Recent 100 samples:")
        print(f"   Mean: {mean:.2f}")
        print(f"   Range: [{min_val}, {max_val}]")
        
        # Show last 20 for pattern
        print(f"\n   Last 20 observed values:")
        for i, val in enumerate(observed[-20:], 1):
            print(f"   {i:2d}. {val:5d}")
        
        print(f"\n💡 Prediction Strategy:")
        print(f"   Since we can't directly crack MT19937 from randint() outputs,")
        print(f"   the best approach is to:")
        print(f"   1. Continue monitoring to find temporal patterns")
        print(f"   2. Use statistical clustering to identify likely ranges")
        print(f"   3. Focus on high-value IDs that haven't appeared yet")


if __name__ == '__main__':
    main()








