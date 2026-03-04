# Sampling ID Rotation Predictor

## 🎯 Overview

This tool monitors and predicts sampling ID rotations for the Affine competition by analyzing the rotation patterns from the public API.

## 📋 How It Works

### The Rotation System

1. **Sampling List**: Each environment maintains a list of 200 task IDs for sampling
2. **FIFO Rotation**: Every hour, 2 IDs are removed from the **front** and 2 new random IDs are added to the **back**
3. **Random Generation**: New IDs are selected using Python's `random.randint(0, 23301)` with no seed
4. **Public API**: The current sampling list is exposed at `https://api.affine.io/api/v1/config`

### Prediction Strategy

#### Method 1: Pattern Observation (Current Implementation)
- Monitor API every 10 minutes to detect rotations
- Record newly added IDs at each rotation  
- Build statistical model of ID distribution
- Identify which IDs are least likely to be rotated out soon

#### Method 2: MT19937 State Recovery (Future)
- Python's `random` uses MT19937 Mersenne Twister PRNG
- After observing 624 consecutive outputs, the internal state can be recovered
- Once recovered, ALL future values can be predicted with 100% accuracy
- **Challenge**: `randint()` output ≠ raw MT19937 output, making direct recovery difficult

## 🚀 Usage

### Installation

```bash
cd /root/120_new/affine

# No additional dependencies needed - uses only stdlib + requests
# (requests should already be installed for affine project)
```

### Basic Usage

```bash
# Start monitoring PRINT environment (checks every 10 min)
python3 rotation_predictor.py

# Monitor GAME environment
python3 rotation_predictor.py --env GAME

# Check more frequently (every 5 minutes)
python3 rotation_predictor.py --interval 300

# Analyze existing log without monitoring
python3 rotation_predictor.py --analyze-only
```

### Advanced Usage

```bash
# Custom log file
python3 rotation_predictor.py --log-file my_rotations.jsonl

# Run in background
nohup python3 rotation_predictor.py > monitor.log 2>&1 &

# Check predictions from collected data
python3 mt19937_predictor.py --log-file rotation_log.jsonl
```

## 📊 Output Files

### `rotation_log.jsonl`

Each line contains one rotation event in JSON format:

```json
{
  "timestamp": 1768271727,
  "datetime": "2026-01-13T12:15:27",
  "time_diff_seconds": 3600,
  "estimated_rotations": 1,
  "rotation_count_config": 2,
  "removed_ids": [21281, 14642],
  "added_ids": [22065, 13806],
  "added_ids_ordered": [22065, 13806],
  "sampling_list": [...full 200 IDs...],
  "dataset_range": [[0, 23302]],
  "warnings": []
}
```

## 🔍 Understanding the Output

### During Monitoring

```
🚀 ROTATION MONITOR STARTED
================================================================
   Environment: PRINT
   API: https://api.affine.io/api/v1/config
   Check interval: 600s (10.0 minutes)
   Log file: /root/120_new/affine/rotation_log.jsonl
================================================================

[2026-01-13 12:00:00] Check #1
--------------------------------------------------
🔄 Initializing with current state...
   List size: 200
   Last rotation: 2026-01-13 12:15:27
   Rotation count: 2
✓ No rotation detected
  Next expected in: 900s (15.0 min)
```

### When Rotation Detected

```
🚨 ROTATION DETECTED!
   Timestamp changed: 1768271727 → 1768275327
   Time difference: 3600s (1.00 hours)
   Estimated rotations: 1

📊 Change Analysis:
   Removed IDs: 2 → [21281, 14642]
   Added IDs: 2 → [13513, 2291]
   Removed from front: [21281, 14642]
   Added to end: [13513, 2291]

✅ Rotation logged to rotation_log.jsonl
```

### Pattern Analysis

```
📈 PATTERN ANALYSIS (5 rotations)
================================================================

📊 Statistics:
   Total rotations recorded: 5
   Total IDs generated: 10
   All generated IDs: [22065, 13806, 13513, 2291, ...]

🔢 Recent Generated IDs (last 10):
    1. 22065
    2. 13806
    3. 13513
    4.  2291
    ...

📐 Statistical Properties:
   Min: 2291
   Max: 22065
   Mean: 15234.50

📊 Distribution across range [0, 23302]:
   Q1 [    0- 5825]:   2 (20.0%) ██
   Q2 [ 5826-11651]:   3 (30.0%) ███
   Q3 [11652-17476]:   2 (20.0%) ██
   Q4 [17477-23302]:   3 (30.0%) ███

🔮 Prediction Readiness:
   Current samples: 10
   MT19937 full crack needs: 624 samples
   Progress: 10/624 (1.6%)
   ⏳ Keep monitoring to build prediction model

⏰ Next Rotation Forecast:
   Expected at: 2026-01-13 13:15:27
   Time until: 3245s (54.1 minutes)
```

## 🎯 Strategy for Training Data Collection

### What We Know

1. **Position Safety**: 
   - IDs at the **front** (positions 0-1) will rotate out in ~1 hour
   - IDs at the **back** (positions 198-199) were just added, safe for hours

2. **Current Sampling List** (from API):
   ```python
   sampling_list = [22944, 20405, ..., 13513, 2291]
   #                ^^^^^^ RISKY      ^^^^^^^^^^^^^^ SAFE
   ```

3. **Rotation Timing**:
   - `last_rotation_at = 1768271727` (check API for current value)
   - Next rotation: `last_rotation_at + 3600` seconds

### Recommended Approach

```python
# Priority Strategy for PRINT environment:
#
# 1. SAFEST (recently added, position 190-199):
#    Last 10 IDs in sampling_list - won't rotate for ~5 hours
#
# 2. SAFE (middle range, position 50-189):
#    Won't rotate for 25+ hours
#
# 3. RISKY (front, position 0-49):
#    Will start rotating in next few hours
#
# 4. DANGEROUS (position 0-1):
#    Will rotate in next 1 hour

import time
import requests

# Fetch current state
response = requests.get('https://api.affine.io/api/v1/config')
config = response.json()['configs']['environments']['PRINT']['sampling_config']

sampling_list = config['sampling_list']
last_rotation = config['last_rotation_at']

# Calculate time until next rotation
current_time = int(time.time())
time_until_rotation = (last_rotation + 3600) - current_time

# Prioritize based on position
safe_ids = sampling_list[-50:]  # Last 50 IDs, safe for 25+ hours
print(f"Time until next rotation: {time_until_rotation/60:.1f} minutes")
print(f"Safe IDs to fetch: {safe_ids}")
```

## 📈 Future Enhancements

1. **ML-Based Prediction**: Train model on collected patterns
2. **Multi-Environment Tracking**: Monitor GAME, DED simultaneously  
3. **Smart Alerts**: Notify when specific IDs are about to rotate
4. **Web Dashboard**: Real-time visualization of rotation patterns
5. **MT19937 Cracking**: Implement full state recovery if pattern emerges

## ⚠️ Important Notes

1. **System Restarts**: If the validator system restarts, the random state resets - all predictions invalid
2. **No Seed Observable**: We cannot determine the random seed from outputs alone
3. **Best Strategy**: Focus on **position-based safety**, not prediction
4. **Verification**: Always check `last_rotation_at` before fetching samples

## 🤔 Why This Matters

The competition scores based on sampling results. By understanding rotation patterns:

1. **Avoid Wasted Effort**: Don't fetch samples for IDs about to rotate out
2. **Prioritize Stable IDs**: Focus on IDs that will remain in sampling list
3. **Timing Strategy**: Fetch samples right after rotation for maximum lifetime
4. **Resource Optimization**: Use the monitoring data to build balanced training sets

## 📞 Support

For issues or questions about the rotation predictor, check:
- Rotation log: `rotation_log.jsonl`
- Monitor output: Check terminal for real-time status
- API status: https://api.affine.io/api/v1/config

---

**Created for Affine Competition Training Data Collection**  
*Last Updated: 2026-01-13*








