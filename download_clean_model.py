"""
Download ONLY the correct model files from the corrupted repo.
Avoids downloading the orphaned -of-00004 files.
"""

from huggingface_hub import hf_hub_download, snapshot_download
import json
import os
import requests

REPO_ID = "sangerno63/affine-5FLigq5fKrQK97m42APAenpxC9BnHKUZH3K2KHT2k7J7S92J"
REVISION = "282b6cae33c0c7d8c3e5ee95c6ea9f1d7fa7399d"
LOCAL_DIR = "model_path"

print("="*80)
print("🔍 SAFE MODEL DOWNLOAD - AVOIDING CORRUPTED FILES")
print("="*80)
print(f"Repo:     {REPO_ID}")
print(f"Revision: {REVISION}")
print(f"Target:   {LOCAL_DIR}")
print()

# Step 1: Download and read the index file
print("📋 Step 1: Downloading index file...")
index_url = f"https://huggingface.co/{REPO_ID}/raw/{REVISION}/model.safetensors.index.json"
response = requests.get(index_url)
index_data = response.json()

# Get the files we actually need
required_files = sorted(set(index_data['weight_map'].values()))

print(f"✅ Index file downloaded")
print(f"\n📦 Required files according to index:")
for f in required_files:
    print(f"  ✓ {f}")

total_params = index_data['metadata']['total_parameters']
total_size_gb = index_data['metadata']['total_size'] / (1024**3)
print(f"\nModel: {total_params:,} parameters ({total_size_gb:.2f} GB)")

# Step 2: Create directory
print(f"\n📁 Step 2: Creating directory {LOCAL_DIR}...")
os.makedirs(LOCAL_DIR, exist_ok=True)

# Step 3: Download ONLY the required files
print(f"\n⬇️  Step 3: Downloading required files...")

files_to_download = [
    "config.json",
    "generation_config.json",
    "model.safetensors.index.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.json",
    "merges.txt",
    "added_tokens.json",
    "chat_template.jinja",
] + required_files

downloaded = []
skipped = []

for filename in files_to_download:
    try:
        print(f"\n  Downloading: {filename}")
        local_path = hf_hub_download(
            repo_id=REPO_ID,
            filename=filename,
            revision=REVISION,
            local_dir=LOCAL_DIR,
            local_dir_use_symlinks=False
        )
        print(f"    ✅ Saved to: {local_path}")
        downloaded.append(filename)
    except Exception as e:
        print(f"    ⚠️  Skipped (not found or error): {e}")
        skipped.append(filename)

print("\n" + "="*80)
print("✅ DOWNLOAD COMPLETE")
print("="*80)
print(f"Downloaded: {len(downloaded)} files")
print(f"Skipped:    {len(skipped)} files")

print(f"\n📋 Downloaded files:")
for f in downloaded:
    print(f"  ✓ {f}")

if skipped:
    print(f"\n⚠️  Skipped files (not critical):")
    for f in skipped:
        print(f"  - {f}")

print("\n" + "="*80)
print("🎯 VERIFICATION")
print("="*80)

# List all safetensors files
import glob
safetensors = glob.glob(f"{LOCAL_DIR}/**/*.safetensors", recursive=True)
print(f"\nSafetensors files in {LOCAL_DIR}:")
for f in sorted(safetensors):
    fname = os.path.basename(f)
    size_gb = os.path.getsize(f) / (1024**3)
    print(f"  {fname}: {size_gb:.2f} GB")

# Check for corruption
has_2_part = any('00002.safetensors' in f for f in safetensors)
has_4_part = any('00004.safetensors' in f for f in safetensors)

print()
if has_2_part and has_4_part:
    print("❌ ERROR: Both -of-00002 and -of-00004 files detected!")
    print("   Download was NOT clean. Please delete and retry.")
elif has_2_part:
    print("✅ SUCCESS: Clean 2-part model downloaded")
elif has_4_part:
    print("✅ SUCCESS: Clean 4-part model downloaded")
else:
    print("⚠️  WARNING: No multi-part safetensors found")

print("\n" + "="*80)
print(f"🎉 Model ready in: {LOCAL_DIR}")
print("="*80)
