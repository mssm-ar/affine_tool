#!/usr/bin/env python3
"""
Upload the fixed tokenizer_config.json to HuggingFace for the new model
Following sprite707's approach: Change tokenizer_class to LlamaTokenizerFast
"""

import json
from huggingface_hub import HfApi, login
import os

# Model info
model_id = "curli12/Affine-2m11d-5FUFEuZqiLU9GxpHTcojBBvr5gS6sqcnqBQr1sUxNgLhP7B4"

print("=" * 70)
print("Uploading Fixed tokenizer_config.json")
print(f"Model: {model_id}")
print("=" * 70)
print()

# Load the fixed tokenizer config
with open('/root/120_new/affine/tokenizer_config_fixed.json', 'r') as f:
    tokenizer_config = json.load(f)

print("✅ Loaded tokenizer_config.json")
print(f"   tokenizer_class: {tokenizer_config.get('tokenizer_class')}")
print(f"   model_max_length: {tokenizer_config.get('model_max_length')}")
print(f"   Has chat_template: {bool(tokenizer_config.get('chat_template'))}")
print(f"   Has auto_map: {bool(tokenizer_config.get('auto_map'))}")
print()

# Verify it's correct
if tokenizer_config.get('tokenizer_class') != 'LlamaTokenizerFast':
    print("❌ ERROR: tokenizer_class is not LlamaTokenizerFast!")
    print(f"   Current: {tokenizer_config.get('tokenizer_class')}")
    exit(1)

# Login to HuggingFace
print("🔐 Logging in to HuggingFace...")
try:
    # Try to use token from environment or config
    token = os.getenv("HF_TOKEN")
    if token:
        login(token=token)
    else:
        login()  # Will prompt if needed
    print("✅ Logged in!")
except Exception as e:
    print(f"❌ Login failed: {e}")
    print("   Make sure HF_TOKEN is set or run: huggingface-cli login")
    exit(1)

# Upload
print()
print(f"📤 Uploading to {model_id}...")
api = HfApi()

try:
    api.upload_file(
        path_or_fileobj='/root/120_new/affine/tokenizer_config_fixed.json',
        path_in_repo="tokenizer_config.json",
        repo_id=model_id,
        repo_type="model",
        commit_message="Fix: Change tokenizer_class to LlamaTokenizerFast (sprite707 approach for Chutes deployment)"
    )
    print("✅ Uploaded successfully!")
    print()
    print("📋 Getting commit hash...")
    
    # Get the latest commit
    repo_info = api.repo_info(repo_id=model_id, repo_type="model")
    latest_commit = repo_info.sha
    print(f"✅ New commit hash: {latest_commit}")
    print()
    print("📋 Next steps:")
    print(f"  1. Update tmp_chute.py:")
    print(f"     • model_name: {model_id}")
    print(f"     • revision: {latest_commit}")
    print("  2. Deploy and test!")
    
except Exception as e:
    print(f"❌ Upload failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
