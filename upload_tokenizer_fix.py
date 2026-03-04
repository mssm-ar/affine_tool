#!/usr/bin/env python3
"""
Upload the fixed tokenizer_config.json to HuggingFace
This matches sprite707's approach - only change tokenizer_class to LlamaTokenizerFast
"""

import json
from huggingface_hub import HfApi, login
import os

# Model info
model_id = "curli12/Affine-2m10dv2-5G6p2ogtftr3RHnNSLacHEmQ33zj7mAqjKi8Rp56wvCGZchK"

print("=" * 70)
print("Uploading Fixed tokenizer_config.json")
print("=" * 70)
print()

# Load the fixed tokenizer config
with open('/root/120_new/affine/tokenizer_config_sprite707_style.json', 'r') as f:
    tokenizer_config = json.load(f)

print("✅ Loaded tokenizer_config.json")
print(f"   tokenizer_class: {tokenizer_config.get('tokenizer_class')}")
print(f"   Has chat_template: {bool(tokenizer_config.get('chat_template'))}")
print(f"   Has auto_map: {bool(tokenizer_config.get('auto_map'))}")
print()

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
        path_or_fileobj='/root/120_new/affine/tokenizer_config_sprite707_style.json',
        path_in_repo="tokenizer_config.json",
        repo_id=model_id,
        repo_type="model",
        commit_message="Fix: Change tokenizer_class to LlamaTokenizerFast (sprite707 approach)"
    )
    print("✅ Uploaded successfully!")
    print()
    print("📋 Next steps:")
    print("  1. Get the new commit hash")
    print("  2. Update tmp_chute.py with new revision")
    print("  3. Deploy and test!")
    
except Exception as e:
    print(f"❌ Upload failed: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
