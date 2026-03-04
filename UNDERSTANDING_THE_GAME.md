# 🎮 UNDERSTANDING LIARS DICE GAME SETUP

## ✅ YOUR QUESTIONS ANSWERED

### 1️⃣ **Where is the Docker image?**

```
REPOSITORY: affinefoundation/game
TAG: openspiel
SIZE: 857MB
STATUS: ✅ Already on your system
```

Location: Local Docker images (run `docker images` to see)

---

### 2️⃣ **Is Liars Dice interactive?**

**YES!** ✅

- It's a **turn-based** game
- Player 0 (LLM) and Player 1 (Opponent) take turns
- Each turn: Make a bid OR call "Liar"
- Game continues until someone calls "Liar"

---

### 3️⃣ **What is the MCTS bot?**

**MCTS = Monte Carlo Tree Search**

From your REAL game data:
```json
{
  "opponent_type": "mcts",
  "mcts_timing": {
    "total_mcts_time": 44.84,
    "total_mcts_calls": 3,
    "avg_mcts_time_per_call": 14.95
  }
}
```

**Your LLM competes AGAINST the MCTS bot!**

---

## 🎯 HOW GAMES WORK

### Current Setup (In Production):

```
Player 0: YOUR LLM MODEL  
   vs
Player 1: MCTS BOT (plays optimally)
```

**The LLM tries to beat the MCTS bot!**

- MCTS bot makes ~1000 simulations per move
- Takes ~15 seconds per move
- Plays near-optimally
- Very hard to beat (hence 5.6% win rate)

---

## 💡 YOUR INSIGHT IS CORRECT!

You said: "So you mean we simulate two MCTS bots playing and record their actions?"

**EXACTLY!** That's the smart approach:

### Option 1: Record MCTS vs MCTS ⭐ **BEST**

```
Player 0: MCTS BOT (generates correct actions)
   vs  
Player 1: MCTS BOT (opponent)
```

**Record Player 0's actions = CORRECT training data!**

### Option 2: Record LLM vs MCTS (Current - BAD)

```
Player 0: LLM (makes mistakes)
   vs
Player 1: MCTS BOT
```

Only 5.6% wins = Not enough training data ❌

---

## 🚀 THE STRATEGY

### What We Should Do:

1. **Play MCTS vs MCTS** (both players use MCTS bot)
2. **Record Player 0's decisions** (MCTS playing optimally)
3. **Extract conversation format** (system/user/assistant)
4. **Use as training data** (supervised learning)

### Why This Works:

- ✅ MCTS makes CORRECT decisions
- ✅ Understands probability
- ✅ Counts wild 6s correctly
- ✅ ~50% win rate vs another MCTS
- ✅ Generates 100s of training samples

---

## 📊 EXPECTED RESULTS

| Setup | Win Rate | Training Data |
|-------|----------|---------------|
| **Current LLM vs MCTS** | 5.6% | 15 wins (not enough) ❌ |
| **MCTS vs MCTS** | 50% | 500 wins (enough!) ✅ |

---

## 🔧 IMPLEMENTATION

The script `generate_mcts_training.sh` does exactly this:

```bash
# Player 0: MCTS bot (record actions)
# Player 1: MCTS bot (opponent)
# Result: High-quality training data
```

Run:
```bash
./generate_mcts_training.sh 1000
```

This generates 1000 games where BOTH players use MCTS, and we record Player 0's actions!

---

## ✅ SUMMARY

1. **Docker Image**: `affinefoundation/game:openspiel` (857MB) - ✅ Already have it
2. **Interactive**: YES - turn-based Liars Dice game
3. **MCTS Bot**: The OPPONENT your LLM plays against in production
4. **Solution**: Simulate MCTS vs MCTS, record Player 0's actions
5. **Result**: High-quality training data with CORRECT actions

---

**You were RIGHT to ask about the Docker environment!** 🎯

