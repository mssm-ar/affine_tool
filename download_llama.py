#!/usr/bin/env python3
"""
Download Llama-3.1-70B-Instruct model to model_path directory.

Usage:
    python3 download_llama.py
"""

import os
import sys
from huggingface_hub import snapshot_download
from pathlib import Path

# Configuration
MODEL_ID = 'meta-llama/Llama-3.1-70B-Instruct'
TARGET_DIR = '/root/120_new/affine/model_path'

def check_existing_files(target_dir):
    """Check if target directory has existing files."""
    if not os.path.exists(target_dir):
        return False, 0
    
    files = [f for f in os.listdir(target_dir) if os.path.isfile(os.path.join(target_dir, f))]
    return len(files) > 0, len(files)

def download_model():
    """Download the model."""
    print('=' * 60)
    print('DOWNLOADING LLAMA-3.1-70B-INSTRUCT')
    print('=' * 60)
    print(f'Model: {MODEL_ID}')
    print(f'Target: {TARGET_DIR}')
    print()
    
    # Check existing files
    has_files, file_count = check_existing_files(TARGET_DIR)
    if has_files:
        print(f'⚠️  WARNING: {TARGET_DIR} already contains {file_count} files')
        print('   This will download the model to that directory')
        print('   Existing files may be overwritten!')
        print()
        response = input('Continue? (yes/no): ')
        if response.lower() != 'yes':
            print('❌ Cancelled.')
            return False
    
    # Create target directory if it doesn't exist
    os.makedirs(TARGET_DIR, exist_ok=True)
    
    print('📥 Starting download...')
    print('   Note: This is a 70B model (~140GB), download will take time')
    print('   Make sure you have enough disk space!')
    print()
    
    try:
        # Download the model
        downloaded_path = snapshot_download(
            repo_id=MODEL_ID,
            local_dir=TARGET_DIR,
            local_dir_use_symlinks=False,
            resume_download=True,  # Resume if interrupted
        )
        
        print()
        print('=' * 60)
        print('✅ DOWNLOAD COMPLETE!')
        print('=' * 60)
        print(f'Model downloaded to: {downloaded_path}')
        print()
        print('To use the model:')
        print(f'  from transformers import AutoModelForCausalLM')
        print(f'  model = AutoModelForCausalLM.from_pretrained("{TARGET_DIR}")')
        
        return True
        
    except KeyboardInterrupt:
        print()
        print('❌ Download interrupted by user')
        print('   You can resume by running this script again')
        return False
    except Exception as e:
        print()
        print(f'❌ Error during download: {e}')
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = download_model()
    sys.exit(0 if success else 1)
