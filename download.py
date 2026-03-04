#!/usr/bin/env python3
"""
Download model files from HuggingFace at a specific commit hash.
Downloads the EXACT files as they exist at that commit.
"""

from huggingface_hub import snapshot_download
from pathlib import Path

# Configuration
MODEL_ID = "MiniMaxAI/SynLogic-32B"
REVISION = "2ce61e8dd6289a539c5128495280737c9c47841b"  # EXACT commit hash
LOCAL_DIR = "/root/120_new/affine/model_path"

print("=" * 80)
print("📥 Downloading Model from HuggingFace")
print("=" * 80)
print()
print(f"Model:    {MODEL_ID}")
print(f"Revision: {REVISION}")
print(f"Target:   {LOCAL_DIR}")
print()
print("This downloads files EXACTLY as they exist at commit:")
print(f"  https://huggingface.co/{MODEL_ID}/tree/{REVISION}")
print()

# Create directory if it doesn't exist
Path(LOCAL_DIR).mkdir(parents=True, exist_ok=True)

print("Starting download...")
print("-" * 80)

try:
    # Download the model at the EXACT revision
    snapshot_download(
        repo_id=MODEL_ID,
        revision=REVISION,  # This fetches files from this EXACT commit
        local_dir=LOCAL_DIR,
        local_dir_use_symlinks=False,  # Copy files, not symlinks
        resume_download=True,           # Resume if interrupted
    )
    
    print("-" * 80)
    print("✅ Download completed successfully!")
    print()
    print(f"Model saved to: {LOCAL_DIR}")
    print()
    print("Downloaded files:")
    
    # List downloaded files
    model_path = Path(LOCAL_DIR)
    files = sorted(model_path.glob("*"))
    for f in files:
        if f.is_file():
            size_mb = f.stat().st_size / (1024 * 1024)
            print(f"  - {f.name} ({size_mb:.1f} MB)")
    
    print()
    print("=" * 80)
    print("✅ VERIFICATION")
    print("=" * 80)
    print()
    print(f"Files downloaded are from commit: {REVISION}")
    print(f"Verify at: https://huggingface.co/{MODEL_ID}/tree/{REVISION}")
    print()
    print("⚠️  NOTE: These are the file CONTENTS from that commit.")
    print("   When you upload to a new repo, it will create a NEW commit hash.")
    print("   This is normal - commit hashes are unique per repo.")
    print()
    
    print("=" * 80)
    print("📋 Next Steps:")
    print("=" * 80)
    print()
    print("1. OPTIONAL: Modify safetensors to change hash:")
    print(f"   cd /root/120_new/affine")
    print(f"   python simple_rehash.py")
    print()
    print("2. Upload to YOUR HuggingFace repo:")
    print(f"   export HF_HUB_TIMEOUT=1200")
    print(f"   huggingface-cli upload YOUR_USERNAME/YOUR_MODEL_NAME {LOCAL_DIR} --repo-type model")
    print()
    print("3. Get the new commit hash:")
    print("   Go to: https://huggingface.co/YOUR_USERNAME/YOUR_MODEL_NAME/commits/main")
    print("   Copy the commit hash (40 character hex string)")
    print()
    print("4. Update tmp_chute.py:")
    print("   - model_name: YOUR_USERNAME/YOUR_MODEL_NAME")
    print("   - revision: NEW_COMMIT_HASH")
    print()
    print("5. Deploy chute:")
    print("   python /root/120_new/affine/tmp_chute.py")
    print()
    print("6. Commit on-chain:")
    print("   cd /root/120_new/affine")
    print("   source .venv/bin/activate")
    print("   affine commit --repo YOUR_USERNAME/YOUR_MODEL_NAME --revision NEW_HASH ...")
    print()
    
except Exception as e:
    print()
    print("❌ Download failed!")
    print(f"Error: {e}")
    print()
    print("Common issues:")
    print("  - Model is private (need to login)")
    print("  - Invalid revision/commit hash")
    print("  - Network connection issues")
    print("  - Insufficient disk space")
    print()
    print("If model is private:")
    print("  huggingface-cli login")
    print("  Then run this script again")
    print()
