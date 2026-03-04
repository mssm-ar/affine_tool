#!/usr/bin/env python3
"""
Upload the merged production-ready model to HuggingFace.
"""

import os
import subprocess
from pathlib import Path

MODEL_DIR = "/root/120_new/affine/merged_model"
YOUR_USERNAME = "YOUR_HF_USERNAME"  # ← CHANGE THIS!
MODEL_NAME = "Affine-3v2-complete"  # ← Or change to your preferred name

print("=" * 80)
print("📤 UPLOAD MERGED MODEL TO HUGGINGFACE")
print("=" * 80)
print()

# Verify model exists
if not Path(MODEL_DIR).exists():
    print(f"❌ Model not found: {MODEL_DIR}")
    print("Run merge_models.py first!")
    exit(1)

# Check if username is set
if YOUR_USERNAME == "YOUR_HF_USERNAME":
    print("⚠️  Please edit this script first!")
    print()
    print("Open: /root/120_new/affine/upload_merged_model.py")
    print()
    print("Change these lines:")
    print('  YOUR_USERNAME = "YOUR_HF_USERNAME"  # ← Change to your HF username')
    print('  MODEL_NAME = "Affine-3v2-complete"  # ← Change if you want')
    print()
    exit(1)

repo_id = f"{YOUR_USERNAME}/{MODEL_NAME}"

print("Configuration:")
print(f"  Local model: {MODEL_DIR}")
print(f"  Target repo: {repo_id}")
print()

# Check files
model_path = Path(MODEL_DIR)
files = list(model_path.glob("*"))
total_size_gb = sum(f.stat().st_size for f in files if f.is_file()) / (1024**3)

print(f"Files to upload: {len(files)}")
print(f"Total size: {total_size_gb:.2f} GB")
print()

# List key files
print("Key files:")
for name in ["config.json", "tokenizer.json", "model.safetensors.index.json"]:
    if (model_path / name).exists():
        print(f"  ✅ {name}")
    else:
        print(f"  ❌ {name} - MISSING!")

weight_files = list(model_path.glob("*.safetensors"))
print(f"  ✅ {len(weight_files)} weight shard(s)")

print()
print("-" * 80)
print("UPLOADING...")
print("-" * 80)
print()

# Set timeout for large uploads
os.environ["HF_HUB_TIMEOUT"] = "1200"

# Upload using huggingface-cli
try:
    cmd = [
        "huggingface-cli",
        "upload",
        repo_id,
        MODEL_DIR,
        "--repo-type", "model",
    ]
    
    print(f"Running: {' '.join(cmd)}")
    print()
    
    result = subprocess.run(cmd, check=True)
    
    print()
    print("=" * 80)
    print("✅ UPLOAD SUCCESSFUL!")
    print("=" * 80)
    print()
    print(f"Your model is now at: https://huggingface.co/{repo_id}")
    print()
    print("Next steps:")
    print(f"1. Visit: https://huggingface.co/{repo_id}/commits/main")
    print("2. Copy the commit hash (40 character hex string)")
    print("3. Update your chute config:")
    print(f"   - model_name: {repo_id}")
    print("   - revision: <COMMIT_HASH>")
    print("4. Deploy and commit on-chain")
    print()
    
except subprocess.CalledProcessError as e:
    print()
    print("❌ Upload failed!")
    print(f"Error code: {e.returncode}")
    print()
    print("Common issues:")
    print("  - Not logged in: run 'huggingface-cli login'")
    print("  - Repo doesn't exist: create it first on HuggingFace")
    print("  - No write permission")
    print("  - Network issues")
    print()
except FileNotFoundError:
    print("❌ huggingface-cli not found!")
    print("Install with: pip install huggingface_hub")
    print()
