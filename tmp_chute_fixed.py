import os
from chutes.chute import NodeSelector
from chutes.chute.template.sglang import build_sglang_chute

# FIXED VERSION with better Qwen3 support
chute = build_sglang_chute(
    username="fang000",
    readme="curli12/Affine-3-5G6fnmVT2snVzopBuNKBCvR398b6QoFkqSVAzjgN7cPBDHKj",
    model_name="curli12/Affine-3-5G6fnmVT2snVzopBuNKBCvR398b6QoFkqSVAzjgN7cPBDHKj",
    image="chutes/sglang:latest",  # Changed from nightly-20251212000 to latest
    concurrency=32,
    revision="8ff3d71783c742055aaf4f8f948ac0da343d9540",
    node_selector=NodeSelector(
        gpu_count=1,
        min_vram_gb_per_gpu=40,
    ),
    max_instances=1,
    scaling_threshold=0.7,
    shutdown_after_seconds=7200,
    engine_args=(
        "--context-length 32768 "
        "--trust-remote-code "  # Added for Qwen3
        "--dtype auto"  # Added for better compatibility
    ),
)
