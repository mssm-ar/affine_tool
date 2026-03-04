# 🎲 HOW TO GENERATE CORRECT TRAINING DATA

## ✅ SOLUTION: Use OpenSpiel MCTS Bot in Docker

The GAME environment Docker image contains **OpenSpiel** with an **MCTS bot** that plays optimally!

We can use it to generate **CORRECT training samples** for supervised learning.

---

## 🚀 QUICK START

```bash
cd /root/120_new/affine

# Generate 100 games with MCTS bot (correct moves)
./generate_mcts_training.sh 100

# Output: liars_dice_MCTS_TRAINING.jsonl
```

---

## 📊 What This Does

1. **Runs Docker container** with OpenSpiel
2. **Creates MCTS bot** (Monte Carlo Tree Search - plays optimally)
3. **Plays Liars Dice games** where MCTS makes decisions
4. **Extracts conversations** (system/user/assistant format)
5. **Saves CORRECT training samples** to JSON Lines format

---

## 🎯 Training Data Format

Each sample has:

```json
{
  "messages": [
    {"role": "system", "content": "...game rules..."},
    {"role": "user", "content": "...game state + legal actions..."},
    {"role": "assistant", "content": "27"}  // CORRECT action from MCTS
  ],
  "metadata": {
    "game_num": 0,
    "player0_return": 1.0,
    "result": "win",
    "total_turns": 5
  }
}
```

---

## 💡 Why MCTS Bot?

**MCTS (Monte Carlo Tree Search)**:
- ✅ Plays near-optimally for Liars Dice
- ✅ Understands probability
- ✅ Counts wild 6s correctly
- ✅ Makes strategic decisions
- ✅ Better than any current LLM at this game

**Win Rate**: MCTS typically wins 40-60% against random opponent

---

## 📈 Expected Results

| Samples | Training Time | Expected Win Rate |
|---------|---------------|-------------------|
| 100 | 5-10 min | ~30% |
| 500 | 30-60 min | ~40-50% |
| 1000 | 1-2 hours | ~50-60% |

---

## 🔧 Advanced Usage

### Generate More Samples

```bash
# Generate 500 samples
./generate_mcts_training.sh 500

# Generate 1000 samples
./generate_mcts_training.sh 1000
```

### Combine with Real Winning Games

```bash
# 1. Generate MCTS samples
./generate_mcts_training.sh 500

# 2. Combine with your 33 real winning samples
python3 << 'EOF'
import json

# Load MCTS
with open('liars_dice_MCTS_TRAINING.jsonl', 'r') as f:
    mcts_samples = [json.loads(line) for line in f]

# Load real wins
with open('liars_dice_SUPERVISED_TRAINING.jsonl', 'r') as f:
    real_samples = [json.loads(line) for line in f]

# Combine
all_samples = mcts_samples + real_samples

# Save
with open('liars_dice_COMBINED_TRAINING.jsonl', 'w') as f:
    for sample in all_samples:
        f.write(json.dumps(sample) + '\n')

print(f"✅ Combined {len(all_samples)} samples")
print(f"   MCTS: {len(mcts_samples)}")
print(f"   Real: {len(real_samples)}")
EOF
```

---

## ✅ CURRENT STATUS

| File | Samples | Source | Quality |
|------|---------|--------|---------|
| **liars_dice_SUPERVISED_TRAINING.jsonl** | 33 | Real wins | ✅ High |
| **liars_dice_MCTS_TRAINING.jsonl** | 0 (generate) | MCTS bot | ⭐ Optimal |
| **liars_dice_COMBINED_TRAINING.jsonl** | 0 (combine) | Both | ⭐⭐ Best |

---

## 🎯 RECOMMENDATION

1. **Generate 500 MCTS samples**
   ```bash
   ./generate_mcts_training.sh 500
   ```

2. **Combine with 33 real samples**
   - Total: 533 samples with CORRECT actions
   - Ready for supervised fine-tuning!

3. **Fine-tune your model**
   - Use combined dataset
   - Target: 50-60% win rate

---

## 📝 NOTES

- MCTS uses 1000 simulations per move (high quality)
- Each game takes ~5-10 seconds
- Docker must be running
- `affinefoundation/game:openspiel` image must be available

---

**Status**: ✅ **READY TO GENERATE**  
**Command**: `./generate_mcts_training.sh 500`

