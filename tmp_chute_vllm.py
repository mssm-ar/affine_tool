import os
from chutes.chute import NodeSelector
from chutes.chute.template.vllm import build_vllm_chute

# VLLM VERSION - Better Qwen3 support
chute = build_vllm_chute(
    username="fang000",
    readme="curli12/Affine-3-5G6fnmVT2snVzopBuNKBCvR398b6QoFkqSVAzjgN7cPBDHKj",
    model_name="curli12/Affine-3-5G6fnmVT2snVzopBuNKBCvR398b6QoFkqSVAzjgN7cPBDHKj",
    image="chutes/vllm:v0.6.6",  # Using vLLM which has better Qwen3 support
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
        "--max-model-len 32768 "
        "--trust-remote-code "
        "--dtype auto"
    ),
)
