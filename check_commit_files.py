import requests

repo = "sangerno63/affine-5FLigq5fKrQK97m42APAenpxC9BnHKUZH3K2KHT2k7J7S92J"
revision = "282b6cae33c0c7d8c3e5ee95c6ea9f1d7fa7399d"

print("="*80)
print(f"📂 FILES AT COMMIT: {revision[:16]}...")
print("="*80)

# Get files at this specific commit
files_url = f"https://huggingface.co/api/models/{repo}/tree/{revision}"
response = requests.get(files_url)

if response.status_code == 200:
    files = response.json()
    
    safetensors = []
    index_files = []
    
    for f in files:
        if 'path' in f:
            path = f['path']
            size_gb = f.get('size', 0) / (1024**3)
            
            if path.endswith('.safetensors'):
                safetensors.append((path, size_gb))
            elif 'index.json' in path:
                index_files.append(path)
    
    print(f"\n🎯 SAFETENSORS FILES ({len(safetensors)}):")
    for path, size in sorted(safetensors):
        print(f"  {path}: {size:.2f} GB")
    
    print(f"\n📋 INDEX FILES ({len(index_files)}):")
    for path in index_files:
        print(f"  {path}")
    
    print("\n" + "="*80)
    print("ANALYSIS")
    print("="*80)
    
    # Check for conflicts
    has_2_parts = any('00002.safetensors' in p for p, _ in safetensors)
    has_4_parts = any('00004.safetensors' in p for p, _ in safetensors)
    
    if has_2_parts and has_4_parts:
        print("❌ CONFLICT DETECTED!")
        print("   Both -of-00002 and -of-00004 files exist!")
        print("   This will cause model loading to fail!")
    elif has_2_parts:
        print("✅ Clean: Only 2-part model files present")
    elif has_4_parts:
        print("✅ Clean: Only 4-part model files present")
    
    total_size = sum(size for _, size in safetensors)
    print(f"\n📦 Total model size: {total_size:.2f} GB")
    
else:
    print(f"Error: {response.status_code}")

print("="*80)
