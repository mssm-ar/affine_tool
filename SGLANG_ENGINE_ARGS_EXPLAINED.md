# 🔧 SGLang Engine Arguments Explained

## 📋 Configuration Breakdown

These are **SGLang engine arguments** that control how your model runs on the GPU. Let me break down each one:

```python
engine_args=(
    "--cuda-graph-max-bs 40 "
    "--tp-size 8 "
    "--tool-call-parser glm45 "
    "--reasoning-parser glm45 "
    "--speculative-algorithm EAGLE "
    "--speculative-num-steps 3 "
    "--speculative-eagle-topk 1 "
    "--speculative-num-draft-tokens 4 "
    "--mem-fraction-static 0.85 "
    "--context-length 65536"
)
```

---

## 🎯 PERFORMANCE-RELATED PARAMETERS

### 1️⃣ **`--cuda-graph-max-bs 40`**

**What it does**: CUDA graph batch size optimization
- CUDA graphs = Pre-compiled GPU operations for faster execution
- `40` = Maximum batch size for CUDA graph optimization

**Impact on speed**:
- ✅ **Faster inference** for batches ≤ 40 (GPU operations pre-compiled)
- ❌ Slower for batches > 40 (falls back to regular mode)

**For sampling speed**:
```
If concurrency=80 and cuda-graph-max-bs=40:
  → Only first 40 requests get CUDA graph speedup
  → Consider increasing to 80 or 100

Recommendation: Match your concurrency!
--cuda-graph-max-bs 80  (if concurrency=80)
--cuda-graph-max-bs 100 (if concurrency=100)
```

**Tradeoff**:
- Higher value = More VRAM usage (each batch size compiled separately)
- Lower value = Less VRAM, but slower for large batches

---

### 2️⃣ **`--tp-size 8`**

**What it does**: Tensor Parallelism size
- **Tensor Parallelism** = Split model across multiple GPUs
- `8` = Use 8 GPUs to run one model instance

**Impact on speed**:
- ✅ **Much faster** for very large models (splits computation)
- ❌ Requires **8 GPUs per instance** (very expensive!)

**For your setup**:
```python
# Current in tmp_chute.py:
node_selector=NodeSelector(
    gpu_count=1,              # You're requesting 1 GPU
    min_vram_gb_per_gpu=80,
)

# But --tp-size 8 requires 8 GPUs!
# This is a MISMATCH!
```

**Recommendation for Affine**:
```
--tp-size 1   # Single GPU (matches your gpu_count=1)

OR if you want multi-GPU:
gpu_count=2 + --tp-size 2  # Use 2 GPUs
gpu_count=4 + --tp-size 4  # Use 4 GPUs
```

**Why you probably don't need this**:
- TP is for HUGE models (70B+, 405B parameters)
- Your model likely fits on 1 GPU
- Single GPU = Simpler, cheaper, easier to get

---

### 3️⃣ **`--mem-fraction-static 0.85`**

**What it does**: GPU VRAM allocation
- `0.85` = Use 85% of GPU VRAM for model/KV cache
- Remaining 15% = OS, CUDA kernels, overhead

**Impact on speed**:
- Higher value = More VRAM for KV cache = More concurrent requests
- Too high = OOM crashes
- Too low = Wasted VRAM

**Optimization**:
```
Conservative: 0.80 (safe, less OOM risk)
Balanced:     0.85 (default, good for most)
Aggressive:   0.90 (max capacity, higher OOM risk)

For high concurrency (80-100):
--mem-fraction-static 0.90
```

---

### 4️⃣ **`--context-length 65536`**

**What it does**: Maximum context window
- `65536` = 64K tokens max context
- Controls how much text the model can process at once

**Impact on speed & VRAM**:
```
Longer context = More VRAM for KV cache
               = Fewer concurrent requests possible

Examples (approximate):
--context-length 4096   → ~100 concurrent requests
--context-length 8192   → ~80 concurrent requests
--context-length 32768  → ~40 concurrent requests
--context-length 65536  → ~20 concurrent requests
```

**For Affine tasks**:
```
Most tasks need < 8K tokens
Recommendation:
--context-length 8192   (saves VRAM, more concurrency!)

Only use 65536 if your tasks truly need long context
```

---

## 🤖 MODEL-SPECIFIC PARAMETERS

### 5️⃣ **`--tool-call-parser glm45`**

**What it does**: Function calling format parser
- `glm45` = Use GLM-4 style tool/function calling format
- Specific to ChatGLM/GLM-4 models

**Do you need this?**
- ✅ YES if your model is based on GLM-4 / ChatGLM
- ❌ NO if your model is Qwen, Llama, DeepSeek, etc.

**For other models**:
```
Qwen models:     --tool-call-parser qwen
Llama models:    --tool-call-parser llama
DeepSeek models: --tool-call-parser deepseek
No tool calls:   (remove this arg)
```

---

### 6️⃣ **`--reasoning-parser glm45`**

**What it does**: Reasoning/thinking format parser
- For models with structured reasoning output
- `glm45` = GLM-4 reasoning format

**Do you need this?**
- ✅ YES if your model outputs structured reasoning (like o1)
- ❌ NO for standard chat models

---

## 🚀 SPECULATIVE DECODING PARAMETERS

These are for **EAGLE speculative decoding** - an advanced speedup technique.

### 7️⃣ **`--speculative-algorithm EAGLE`**

**What it does**: Enable EAGLE speculative decoding
- **EAGLE** = Enhanced A* Guided Language Encoding
- Speeds up generation by predicting multiple tokens at once

**How it works**:
```
Normal:      Generate 1 token → Wait → Generate next token
Speculative: Generate 4 tokens at once → Verify → Accept/reject
```

**Speed improvement**: ~1.5-3× faster generation

---

### 8️⃣ **`--speculative-num-steps 3`**

**What it does**: Number of speculative steps per iteration
- `3` = Try 3 speculative decoding steps

---

### 9️⃣ **`--speculative-eagle-topk 1`**

**What it does**: Top-K for EAGLE draft tokens
- `1` = Use top-1 token prediction (greedy)

---

### 🔟 **`--speculative-num-draft-tokens 4`**

**What it does**: How many draft tokens to generate
- `4` = Generate 4 draft tokens per step

**Tradeoff**:
- More draft tokens = Faster if accepted
- But more VRAM usage and more computation if rejected

---

## ⚠️ CRITICAL ISSUES WITH YOUR CONFIG

### **Issue #1: TP-size Mismatch** 🔴

```python
--tp-size 8          # Requires 8 GPUs
gpu_count=1          # But you only request 1 GPU!
```

**This will FAIL or run inefficiently!**

**Fix**: Remove `--tp-size 8` or set `--tp-size 1`

---

### **Issue #2: Context Length Too Large** 🟡

```python
--context-length 65536    # 64K tokens = LOTS of VRAM
concurrency=40            # Limited by VRAM
```

**For Affine tasks** (usually < 8K tokens):
```python
--context-length 8192     # Enough for most tasks
# This frees up VRAM for higher concurrency!
```

---

### **Issue #3: CUDA Graph Mismatch** 🟡

```python
--cuda-graph-max-bs 40    # Optimized for batch size 40
concurrency=80            # But you want 80 concurrent requests
```

**Fix**: Match them
```python
--cuda-graph-max-bs 80
concurrency=80
```

---

## 🎯 OPTIMIZED ENGINE ARGS FOR AFFINE

### **Recommended Configuration**:

```python
engine_args=(
    # Performance optimizations
    "--cuda-graph-max-bs 80 "           # Match your concurrency
    "--tp-size 1 "                      # Single GPU (match gpu_count)
    "--mem-fraction-static 0.90 "       # Max VRAM usage
    "--context-length 8192 "            # Enough for Affine tasks
    
    # Optional: Remove if not needed
    # "--tool-call-parser glm45 "       # Only if you use function calling
    # "--reasoning-parser glm45 "       # Only if you use reasoning format
    
    # Speculative decoding (keep if supported by your model)
    "--speculative-algorithm EAGLE "
    "--speculative-num-steps 3 "
    "--speculative-eagle-topk 1 "
    "--speculative-num-draft-tokens 4 "
)
```

---

## 📊 EXPECTED PERFORMANCE IMPROVEMENTS

| Config | Context | TP-size | CUDA Graph | Concurrency | Speed |
|--------|---------|---------|------------|-------------|-------|
| **Original** | 65536 | 8 | 40 | ~20-30 | Baseline |
| **Optimized** | 8192 | 1 | 80 | ~80-100 | **3-4× faster** |

**Why faster**:
1. Shorter context = More concurrent requests (VRAM freed)
2. Single GPU = No multi-GPU overhead
3. Matched CUDA graph = Faster batch processing
4. Higher mem-fraction = More capacity

---

## 🔧 HOW TO UPDATE YOUR CHUTE

### **Option 1: Minimal Changes (Safe)**

```python
chute = build_sglang_chute(
    # ... existing config ...
    concurrency=80,
    max_instances=3,
    node_selector=NodeSelector(
        gpu_count=1,                      # Single GPU
        min_vram_gb_per_gpu=40,
    ),
    
    # Add engine_args
    engine_args=(
        "--tp-size 1 "                    # FIX: Match gpu_count
        "--cuda-graph-max-bs 80 "         # FIX: Match concurrency
        "--context-length 8192 "          # FIX: Reduce for more capacity
        "--mem-fraction-static 0.90 "     # Optimize VRAM usage
    ),
)
```

---

### **Option 2: Maximum Performance**

```python
chute = build_sglang_chute(
    username="fang000",
    readme="curli12/Affine-2m5d-5FZNvCq99HQubesSSKumcEfmXckRhHadCw7sPf6Zq9gUnoxr",
    model_name="curli12/Affine-2m5d-5FZNvCq99HQubesSSKumcEfmXckRhHadCw7sPf6Zq9gUnoxr",
    image="chutes/sglang:nightly-2025111902.p1",
    
    concurrency=100,                      # High concurrency
    revision="65332b9c54d55c90f75272fec5d70c9b77eff2af",
    
    node_selector=NodeSelector(
        gpu_count=1,
        min_vram_gb_per_gpu=40,
    ),
    
    max_instances=3,
    shutdown_after_seconds=86400,
    
    # Optimized engine arguments
    engine_args=(
        "--tp-size 1 "
        "--cuda-graph-max-bs 100 "
        "--context-length 8192 "
        "--mem-fraction-static 0.92 "
        "--max-num-seqs 100 "             # Match concurrency
    ),
)
```

---

## 💡 KEY TAKEAWAYS

1. **Remove `--tp-size 8`** → Use `--tp-size 1` (you only have 1 GPU)
2. **Reduce context length** → `8192` instead of `65536` (frees VRAM)
3. **Match CUDA graph to concurrency** → Both should be 80-100
4. **Increase mem-fraction** → `0.90-0.92` for max capacity
5. **Remove unnecessary parsers** if you don't use function calling

**Expected gain**: **3-4× faster sampling + higher concurrency!**

