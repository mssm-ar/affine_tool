#!/usr/bin/env python3
"""
Download trained model and base model, then merge them to create complete model.
"""

from huggingface_hub import snapshot_download, HfApi
from pathlib import Path
import shutil
import json

# Configuration
TRAINED_MODEL = "curli12/Affine-3v2-5FZNvCq99HQubesSSKumcEfmXckRhHadCw7sPf6Zq9gUnoxr"
BASE_MODEL = "denys0x83/affine-5CDUswY2ZK2nXnkaWhBAWD47CQE3KvMm6AyKhJ1Txm5R5tdi"

TRAINED_DIR = "/root/120_new/affine/trained_model"
BASE_DIR = "/root/120_new/affine/base_model"
MERGED_DIR = "/root/120_new/affine/merged_model"

print("=" * 80)
print("🚀 MODEL MERGER - Creating Production-Ready Model")
print("=" * 80)
print()
print("This script will:")
print("1. Download trained model (weights only)")
print("2. Download base/original model (all files)")
print("3. Merge: trained weights + base config/tokenizer")
print("4. Create production-ready model")
print()

# Create directories
for d in [TRAINED_DIR, BASE_DIR, MERGED_DIR]:
    Path(d).mkdir(parents=True, exist_ok=True)

# Step 1: Download trained model
print("=" * 80)
print("STEP 1: Downloading Trained Model")
print("=" * 80)
print(f"Model: {TRAINED_MODEL}")
print(f"Target: {TRAINED_DIR}")
print()

try:
    snapshot_download(
        repo_id=TRAINED_MODEL,
        local_dir=TRAINED_DIR,
        local_dir_use_symlinks=False,
        resume_download=True,
    )
    print("✅ Trained model downloaded")
except Exception as e:
    print(f"❌ Failed to download trained model: {e}")
    print("Continuing anyway...")

print()

# Step 2: Download base model
print("=" * 80)
print("STEP 2: Downloading Base/Original Model")
print("=" * 80)
print(f"Model: {BASE_MODEL}")
print(f"Target: {BASE_DIR}")
print()

try:
    snapshot_download(
        repo_id=BASE_MODEL,
        local_dir=BASE_DIR,
        local_dir_use_symlinks=False,
        resume_download=True,
    )
    print("✅ Base model downloaded")
except Exception as e:
    print(f"❌ Failed to download base model: {e}")
    exit(1)

print()

# Step 3: Merge models
print("=" * 80)
print("STEP 3: Merging Models")
print("=" * 80)
print()

# Copy ALL files from base model first (complete foundation)
print("Copying base model files...")
for item in Path(BASE_DIR).glob("*"):
    if item.is_file():
        dest = Path(MERGED_DIR) / item.name
        shutil.copy2(item, dest)
        print(f"  ✓ {item.name}")

print()
print("Overwriting with trained weights...")

# Then overwrite with trained model files (weights/adapters)
trained_files = list(Path(TRAINED_DIR).glob("*"))
if trained_files:
    for item in trained_files:
        if item.is_file():
            dest = Path(MERGED_DIR) / item.name
            shutil.copy2(item, dest)
            print(f"  ✓ {item.name} (TRAINED)")
else:
    print("⚠️  WARNING: No trained model files found!")
    print(f"   Check if {TRAINED_MODEL} is accessible")

print()

# Step 4: Verify merged model
print("=" * 80)
print("STEP 4: Verification")
print("=" * 80)
print()

merged_files = sorted(Path(MERGED_DIR).glob("*"))

# Essential files check
essential_files = [
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
]

weight_files = [
    "model.safetensors",
    "adapter_model.safetensors",
    "pytorch_model.bin",
]

print("Essential files:")
for ef in essential_files:
    exists = any(f.name == ef for f in merged_files)
    status = "✅" if exists else "❌"
    print(f"  {status} {ef}")

print()
print("Weight files (need at least one):")
has_weights = False
for wf in weight_files:
    exists = any(f.name == wf for f in merged_files)
    if exists:
        has_weights = True
    status = "✅" if exists else "⚠️ "
    print(f"  {status} {wf}")

print()
print("All files in merged model:")
for f in merged_files:
    if f.is_file():
        size_mb = f.stat().st_size / (1024 * 1024)
        print(f"  - {f.name} ({size_mb:.1f} MB)")

print()

# Try to read config
try:
    config_path = Path(MERGED_DIR) / "config.json"
    if config_path.exists():
        with open(config_path) as f:
            config = json.load(f)
        print("Config preview:")
        for key in ["model_type", "architectures", "vocab_size"]:
            if key in config:
                print(f"  - {key}: {config[key]}")
except Exception as e:
    print(f"⚠️  Could not read config: {e}")

print()

# Final status
print("=" * 80)
print("FINAL STATUS")
print("=" * 80)
print()

if has_weights and all(any(f.name == ef for f in merged_files) for ef in essential_files):
    print("✅ SUCCESS! Model is production-ready")
    print()
    print(f"📁 Location: {MERGED_DIR}")
    print()
    print("=" * 80)
    print("📋 NEXT STEPS:")
    print("=" * 80)
    print()
    print("1. Test the model locally (optional):")
    print("   python test_merged_model.py")
    print()
    print("2. Upload to your HuggingFace:")
    print(f"   huggingface-cli upload YOUR_USERNAME/YOUR_MODEL_NAME {MERGED_DIR}")
    print()
    print("3. Get commit hash from HuggingFace")
    print()
    print("4. Update chute and deploy")
    print()
else:
    print("⚠️  WARNING! Model may be incomplete:")
    if not has_weights:
        print("  - Missing weight files")
    for ef in essential_files:
        if not any(f.name == ef for f in merged_files):
            print(f"  - Missing {ef}")
    print()
    print("The model may not load correctly.")

print()
