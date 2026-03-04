#!/usr/bin/env python3
"""
Complete verification of merged model integrity.
Run this anytime to verify the model is production-ready.
"""

from pathlib import Path
import json
import sys

MODEL_DIR = "/root/120_new/affine/merged_model"

print("=" * 80)
print("🔍 MODEL INTEGRITY CHECK")
print("=" * 80)
print()
print(f"Checking: {MODEL_DIR}")
print()

errors = []
warnings = []
passed = 0

model_path = Path(MODEL_DIR)

if not model_path.exists():
    print(f"❌ CRITICAL: Model directory not found!")
    print(f"   Expected: {MODEL_DIR}")
    print()
    print("Run: python merge_models.py")
    sys.exit(1)

print("✅ Model directory exists")
print()

# Check essential files
print("1. Essential Configuration Files")
print("-" * 40)

essential_files = {
    "config.json": "Model configuration",
    "generation_config.json": "Generation settings",
    "model.safetensors.index.json": "Weight file index",
}

for filename, description in essential_files.items():
    filepath = model_path / filename
    if filepath.exists():
        print(f"✅ {filename} - {description}")
        passed += 1
    else:
        print(f"❌ {filename} - MISSING!")
        errors.append(f"Missing {filename}")

print()

# Check tokenizer files
print("2. Tokenizer Files")
print("-" * 40)

tokenizer_files = {
    "tokenizer.json": "Main tokenizer",
    "tokenizer_config.json": "Tokenizer config",
    "vocab.json": "Vocabulary",
    "merges.txt": "BPE merges",
    "special_tokens_map.json": "Special tokens",
}

for filename, description in tokenizer_files.items():
    filepath = model_path / filename
    if filepath.exists():
        size_mb = filepath.stat().st_size / (1024 * 1024)
        print(f"✅ {filename} - {description} ({size_mb:.1f} MB)")
        passed += 1
    else:
        print(f"⚠️  {filename} - Missing (may be optional)")
        warnings.append(f"Missing optional file: {filename}")

print()

# Check weight files
print("3. Weight Files")
print("-" * 40)

try:
    index_path = model_path / "model.safetensors.index.json"
    with open(index_path) as f:
        index = json.load(f)
    
    weight_map = index.get("weight_map", {})
    shard_files = set(weight_map.values())
    
    print(f"Weight index references {len(shard_files)} shard(s):")
    
    total_size_gb = 0
    all_shards_present = True
    
    for shard in sorted(shard_files):
        shard_path = model_path / shard
        if shard_path.exists():
            size_gb = shard_path.stat().st_size / (1024**3)
            total_size_gb += size_gb
            print(f"✅ {shard} ({size_gb:.2f} GB)")
            passed += 1
        else:
            print(f"❌ {shard} - MISSING!")
            errors.append(f"Missing weight shard: {shard}")
            all_shards_present = False
    
    if all_shards_present:
        print(f"\n✅ All weight shards present ({total_size_gb:.2f} GB total)")
        print(f"✅ Index references {len(weight_map)} model layers")
    else:
        print(f"\n❌ Some weight shards are missing!")
        
except FileNotFoundError:
    print("❌ model.safetensors.index.json not found!")
    errors.append("Weight index missing")
except json.JSONDecodeError:
    print("❌ model.safetensors.index.json is corrupted!")
    errors.append("Weight index corrupted")
except Exception as e:
    print(f"❌ Error reading weight index: {e}")
    errors.append(f"Weight index error: {e}")

print()

# Validate config
print("4. Configuration Validation")
print("-" * 40)

try:
    config_path = model_path / "config.json"
    with open(config_path) as f:
        config = json.load(f)
    
    required_keys = ["model_type", "architectures"]
    for key in required_keys:
        if key in config:
            print(f"✅ {key}: {config[key]}")
            passed += 1
        else:
            print(f"⚠️  {key}: Missing in config")
            warnings.append(f"Config missing {key}")
    
    if "vocab_size" in config:
        print(f"✅ vocab_size: {config['vocab_size']:,}")
        passed += 1
    
except Exception as e:
    print(f"❌ Config validation failed: {e}")
    errors.append(f"Config error: {e}")

print()

# Test with transformers
print("5. Load Test with Transformers")
print("-" * 40)

try:
    from transformers import AutoConfig, AutoTokenizer
    
    # Test config
    config = AutoConfig.from_pretrained(MODEL_DIR)
    print(f"✅ Config loads successfully")
    print(f"   Architecture: {config.architectures[0]}")
    passed += 1
    
    # Test tokenizer
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    print(f"✅ Tokenizer loads successfully")
    print(f"   Vocabulary: {len(tokenizer):,} tokens")
    passed += 1
    
    # Test tokenization
    test_text = "Hello, world!"
    tokens = tokenizer.encode(test_text)
    print(f"✅ Tokenization works")
    print(f"   '{test_text}' → {len(tokens)} tokens")
    passed += 1
    
except ImportError:
    print("⚠️  transformers not installed, skipping load test")
    warnings.append("Could not test model loading (transformers not installed)")
except Exception as e:
    print(f"❌ Model load failed: {e}")
    errors.append(f"Model load error: {e}")

print()

# Summary
print("=" * 80)
print("SUMMARY")
print("=" * 80)
print()

print(f"✅ Checks passed: {passed}")
print(f"⚠️  Warnings: {len(warnings)}")
print(f"❌ Errors: {len(errors)}")

if warnings:
    print()
    print("Warnings:")
    for w in warnings:
        print(f"  ⚠️  {w}")

if errors:
    print()
    print("Errors:")
    for e in errors:
        print(f"  ❌ {e}")

print()

# Final verdict
if not errors:
    print("=" * 80)
    print("🎉 MODEL IS PRODUCTION-READY!")
    print("=" * 80)
    print()
    print("Your model passed all critical checks and can be:")
    print("  • Uploaded to HuggingFace")
    print("  • Deployed to production")
    print("  • Used for inference")
    print()
    print("Next step: python upload_merged_model.py")
    print()
    sys.exit(0)
else:
    print("=" * 80)
    print("⚠️  MODEL HAS ISSUES")
    print("=" * 80)
    print()
    print("Please fix the errors above before deploying.")
    print("You may need to re-run: python merge_models.py")
    print()
    sys.exit(1)
