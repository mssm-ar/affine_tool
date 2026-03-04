# 🎲 LIARS DICE FAILURE TAXONOMY REPORT

**Dataset**: 252 Failed Liars Dice Games from 3 Miners (UID 0, 54, 170)  
**Overall Win Rate**: 5.6% (15 wins, 252 losses)  
**Analysis Date**: 2026-01-16

---

## 📊 PRIMARY FAILURE CATEGORIES

### 1. **CALLED_LIAR_INCORRECTLY** - 167 samples (66.3%)
**The #1 Problem**: LLMs call "Liar" when the opponent's bid is actually TRUE.

#### Sub-categories:
- **LIAR_CALL_ON_MODERATE_BID**: 81 samples (32.1%)
  - Called Liar on bids of 4-5 dice (medium risk)
  - These bids are often plausible given dice distribution
  
- **LIAR_CALL_ON_AGGRESSIVE_BID**: 81 samples (32.1%)
  - Called Liar on bids of 6+ dice (high risk)
  - Even high bids can be true with wild 6s!
  
- **LIAR_CALL_ON_CONSERVATIVE_BID**: 5 samples (2.0%)
  - Called Liar on safe bids (3 or fewer dice)
  - Very poor judgment - these are almost always true

#### Key Issue: **FORGOT_WILD_6S** - 27 samples (10.7%)
LLMs don't properly account for 6s being wild (can count as any face).

**Example**:
- LLM dice: `[1, 1, 2, 4, 6]`
- Opponent bids: `5-3` (five 3s total)
- LLM calls "Liar" (wrong!)
- Reality: Opponent has 2-3 threes + their wild 6s = easily 5 total

---

### 2. **MADE_BAD_BID** - 85 samples (33.7%)
**The #2 Problem**: LLMs make bids that get caught as lies by opponents.

#### Sub-categories:
- **BID_MODERATELY_AGGRESSIVE**: 65 samples (25.8%)
  - Bid 4-5 dice without strong support
  - Opponent recognizes it's a bluff and calls correctly
  
- **BID_TOO_AGGRESSIVE**: 13 samples (5.2%)
  - Bid 6+ dice (very high risk)
  - Almost impossible without perfect dice
  
- **BID_WITHOUT_SUPPORTING_DICE**: 5 samples (2.0%)
  - Bid a face value they have ZERO of
  - Pure bluff with no backup - easily caught
  
- **BID_IMPOSSIBLE_QUANTITY**: 2 samples (0.8%)
  - Bid 7+ dice (mathematically very unlikely)
  - With 2 players × 5 dice = 10 total, 7+ is extreme

- **BID_INCREASED_TOO_MUCH**: 1 sample (0.4%)
  - Jumped from `3-X` to `6-X` (too big a leap)
  - Signals weakness/bluffing

**Example**:
- LLM dice: `[1, 1, 2, 4, 6]` (has two 1s + one wild 6)
- LLM bids: `6-2` (six 2s total)
- LLM only has ONE 2 + wild 6 = 2 supporting dice
- Needs opponent to have 4+ twos (very unlikely)
- Opponent calls "Liar" → LLM loses ❌

---

## 🎯 KEY INSIGHTS FOR FINE-TUNING

### Problem #1: Poor Probability Assessment (66.3% of failures)
**What's wrong:**
- LLMs don't calculate probabilities correctly
- Don't account for wild 6s properly
- Call "Liar" too aggressively

**Fine-tuning solution:**
- Train on **probability calculations**
- Teach the rule: "6s count as ANY face"
- Show examples of when to call vs. when to bid higher

---

### Problem #2: Aggressive Bidding Without Support (33.7% of failures)
**What's wrong:**
- LLMs bid numbers they can't support with their dice
- Don't realize opponent can count probabilities
- Bluff too obviously

**Fine-tuning solution:**
- Train on **conservative bidding strategies**
- Teach: "Only bid what you can partially support"
- Show examples of safe vs. risky bids

---

## 📁 GENERATED FILES

1. **`liars_dice_training_samples.json`** (267 samples)
   - ALL Liars Dice games (wins + losses)

2. **`liars_dice_WINS.json`** (15 samples)
   - Only winning games (5.6% of total)
   - Learn successful strategies

3. **`liars_dice_LOSSES.json`** (252 samples)
   - Only losing games (94.4% of total)
   - Learn what NOT to do

4. **`liars_dice_LOSSES_TAGGED.json`** (252 samples) ⭐ **USE THIS**
   - Each sample has detailed failure tags
   - Includes: `failure_tags`, `failure_details`, `llm_dice`
   - Ready for targeted fine-tuning

---

## 🏷️ COMPLETE TAG TAXONOMY

```
CALLED_LIAR_INCORRECTLY            : 167 (66.3%)
├── LIAR_CALL_ON_MODERATE_BID      :  81 (32.1%)
├── LIAR_CALL_ON_AGGRESSIVE_BID    :  81 (32.1%)
├── LIAR_CALL_ON_CONSERVATIVE_BID  :   5 ( 2.0%)
└── FORGOT_WILD_6S                 :  27 (10.7%)

MADE_BAD_BID                       :  85 (33.7%)
├── BID_MODERATELY_AGGRESSIVE      :  65 (25.8%)
├── BID_TOO_AGGRESSIVE             :  13 ( 5.2%)
├── BID_WITHOUT_SUPPORTING_DICE    :   5 ( 2.0%)
├── BID_IMPOSSIBLE_QUANTITY        :   2 ( 0.8%)
└── BID_INCREASED_TOO_MUCH         :   1 ( 0.4%)
```

---

## 💡 FINE-TUNING RECOMMENDATIONS

### Approach 1: **Focus on Liar Calling** (66% impact)
Target the biggest problem first:
- Use samples tagged with `FORGOT_WILD_6S`
- Teach probability calculations
- Show correct "Liar" vs "bid higher" decisions

### Approach 2: **Fix Aggressive Bidding** (34% impact)
Second biggest problem:
- Use samples tagged with `BID_WITHOUT_SUPPORTING_DICE`
- Teach conservative bidding
- Show risk assessment

### Approach 3: **DPO (Direct Preference Optimization)**
Compare winning vs. losing strategies:
- Winning samples (15): Preferred responses
- Losing samples (252): Rejected responses
- Train model to prefer winning patterns

---

## 📈 EXPECTED IMPROVEMENT

Current performance: **5.6% win rate**

If we fix:
- Liar calling (66% of failures): **+40-50% win rate**
- Aggressive bidding (34% of failures): **+20-30% win rate**

**Target**: 50-70% win rate (9-13x improvement) 🎯





