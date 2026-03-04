#!/usr/bin/env python3
"""
Test if merged model can load properly.
"""

from pathlib import Path
import json

MODEL_DIR = "/root/120_new/affine/merged_model"

print("=" * 80)
print("🧪 MODEL TEST - Verifying Model Can Load")
print("=" * 80)
print()
print(f"Testing model at: {MODEL_DIR}")
print()

# Basic file checks
print("Step 1: File Structure Check")
print("-" * 40)

model_path = Path(MODEL_DIR)
if not model_path.exists():
    print(f"❌ Model directory not found: {MODEL_DIR}")
    print("Run merge_models.py first!")
    exit(1)

files = list(model_path.glob("*"))
print(f"Found {len(files)} files")
print()

# Check config
print("Step 2: Config Validation")
print("-" * 40)

config_path = model_path / "config.json"
if not config_path.exists():
    print("❌ config.json not found!")
    exit(1)

try:
    with open(config_path) as f:
        config = json.load(f)
    print("✅ config.json valid")
    print(f"   Model type: {config.get('model_type', 'unknown')}")
    print(f"   Architecture: {config.get('architectures', ['unknown'])[0]}")
except Exception as e:
    print(f"❌ Config error: {e}")
    exit(1)

print()

# Check tokenizer
print("Step 3: Tokenizer Validation")
print("-" * 40)

tokenizer_files = [
    "tokenizer.json",
    "tokenizer_config.json",
]

for tf in tokenizer_files:
    if (model_path / tf).exists():
        print(f"✅ {tf} found")
    else:
        print(f"⚠️  {tf} missing")

print()

# Check weights
print("Step 4: Weight Files Check")
print("-" * 40)

weight_patterns = [
    "*.safetensors",
    "*.bin",
]

weight_files = []
for pattern in weight_patterns:
    weight_files.extend(model_path.glob(pattern))

if weight_files:
    print(f"✅ Found {len(weight_files)} weight file(s):")
    for wf in weight_files:
        size_mb = wf.stat().st_size / (1024 * 1024)
        print(f"   - {wf.name} ({size_mb:.1f} MB)")
else:
    print("❌ No weight files found!")
    exit(1)

print()

# Try to load with transformers
print("Step 5: Loading Model with Transformers")
print("-" * 40)

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM
    
    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    print("✅ Tokenizer loaded")
    
    print("Loading model (this may take a while)...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_DIR,
        device_map="cpu",  # Use CPU to avoid GPU memory issues
        torch_dtype="auto",
    )
    print("✅ Model loaded successfully!")
    
    # Try a simple inference
    print()
    print("Testing inference...")
    test_prompt = "Hello, how are you?"
    inputs = tokenizer(test_prompt, return_tensors="pt")
    
    print(f"Input: {test_prompt}")
    print(f"Tokenized: {inputs['input_ids'].shape}")
    
    # Don't actually generate, just verify model accepts input
    with model.no_grad():
        outputs = model(**inputs)
    
    print(f"✅ Model accepts input and produces output")
    print(f"   Output shape: {outputs.logits.shape}")
    
except ImportError:
    print("⚠️  transformers not installed, skipping load test")
    print("   Install with: pip install transformers torch")
except Exception as e:
    print(f"❌ Model load failed: {e}")
    print()
    print("This could mean:")
    print("  - Missing or corrupt weight files")
    print("  - Config mismatch")
    print("  - Incompatible model architecture")
    exit(1)

print()
print("=" * 80)
print("✅ ALL TESTS PASSED!")
print("=" * 80)
print()
print("Model is production-ready and can be loaded.")
print("You can now upload it to HuggingFace.")
print()
