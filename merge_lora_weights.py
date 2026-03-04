#!/usr/bin/env python3
"""
Merge LoRA adapter weights with base model.
"""

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, AutoConfig
from peft import PeftModel
from safetensors.torch import save_file
import os
import shutil
import json
import sys
import time

# Force offline mode
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HUB_OFFLINE'] = '1'

def log(msg):
    """Print with timestamp and flush immediately"""
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

# === CONFIG ===
base_model_dir = "/root/120_new/affine/model_path"
merged_save_dir = "/root/120_new/affine/model_path_merged"

log("Starting merge process...")
log(f"Base model dir: {base_model_dir}")
log(f"Merged save dir: {merged_save_dir}")

os.makedirs(merged_save_dir, exist_ok=True)
log("Created output directory")

# Load base model
log("STEP 1: Loading base model...")
try:
    base = AutoModelForCausalLM.from_pretrained(
        base_model_dir,
        device_map="cpu",
        torch_dtype=torch.float16,
        trust_remote_code=True,
        local_files_only=True
    )
    log("✓ Base model loaded successfully")
except Exception as e:
    log(f"✗ ERROR loading base model: {e}")
    sys.exit(1)

# Load LoRA adapter
log("STEP 2: Loading LoRA adapter...")
try:
    lora = PeftModel.from_pretrained(base, base_model_dir, local_files_only=True)
    log("✓ LoRA adapter loaded successfully")
except Exception as e:
    log(f"✗ ERROR loading LoRA adapter: {e}")
    sys.exit(1)

# Merge the LoRA adapter into the base
log("STEP 3: Merging LoRA weights into base model...")
try:
    merged = lora.merge_and_unload()
    log("✓ LoRA weights merged successfully")
except Exception as e:
    log(f"✗ ERROR merging weights: {e}")
    sys.exit(1)

# Save model weights directly using safetensors
log("STEP 4: Extracting state dict...")
try:
    state_dict = merged.state_dict()
    log(f"✓ State dict extracted, {len(state_dict)} parameters")
except Exception as e:
    log(f"✗ ERROR extracting state dict: {e}")
    sys.exit(1)

# Save in sharded format (5GB chunks)
log("STEP 5: Sharding and saving model weights...")
max_shard_size = 5 * 1024 * 1024 * 1024  # 5GB
current_size = 0
current_shard = {}
shard_index = 1
total_params = len(state_dict)
processed = 0

try:
    for key, value in state_dict.items():
        processed += 1
        if processed % 100 == 0:
            log(f"  Processing parameter {processed}/{total_params}: {key[:50]}...")
        
        param_size = value.numel() * value.element_size()
        
        if current_size + param_size > max_shard_size and current_shard:
            # Save current shard
            shard_name = f"model-{shard_index:05d}-of-{total_params:05d}.safetensors"
            log(f"  Saving shard {shard_index} ({len(current_shard)} params, {current_size/1024**3:.2f}GB)...")
            save_file(current_shard, os.path.join(merged_save_dir, shard_name))
            log(f"  ✓ Saved shard {shard_index}: {shard_name}")
            current_shard = {}
            current_size = 0
            shard_index += 1
        
        current_shard[key] = value.cpu()
        current_size += param_size

    # Save final shard
    if current_shard:
        shard_name = f"model-{shard_index:05d}-of-{shard_index:05d}.safetensors"
        log(f"  Saving final shard {shard_index} ({len(current_shard)} params, {current_size/1024**3:.2f}GB)...")
        save_file(current_shard, os.path.join(merged_save_dir, shard_name))
        log(f"  ✓ Saved final shard {shard_index}: {shard_name}")
    
    log("✓ All model weights saved")
except Exception as e:
    log(f"✗ ERROR saving weights: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Save config
log("STEP 6: Saving config...")
try:
    config = AutoConfig.from_pretrained(base_model_dir, trust_remote_code=True, local_files_only=True)
    config.save_pretrained(merged_save_dir)
    log("✓ Config saved")
except Exception as e:
    log(f"✗ ERROR saving config: {e}")
    sys.exit(1)

# Save tokenizer
log("STEP 7: Saving tokenizer...")
try:
    tokenizer = AutoTokenizer.from_pretrained(base_model_dir, trust_remote_code=True, local_files_only=True)
    tokenizer.save_pretrained(merged_save_dir)
    log("✓ Tokenizer saved")
except Exception as e:
    log(f"✗ ERROR saving tokenizer: {e}")
    sys.exit(1)

# Copy other important files
log("STEP 8: Copying additional files...")
for file in ["chat_template.jinja", "generation_config.json", "README.md"]:
    src = os.path.join(base_model_dir, file)
    dst = os.path.join(merged_save_dir, file)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        log(f"  ✓ Copied {file}")

log(f"\n✅ DONE! Merged model saved to: {merged_save_dir}")
