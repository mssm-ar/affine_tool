import os
from chutes.chute import NodeSelector
from chutes.chute.template.sglang import build_sglang_chute

chute = build_sglang_chute(
    username="Ethan000",
    readme="curli12/Affine-2m11d-5FUFEuZqiLU9GxpHTcojBBvr5gS6sqcnqBQr1sUxNgLhP7B4",
    model_name="curli12/Affine-2m11d-5FUFEuZqiLU9GxpHTcojBBvr5gS6sqcnqBQr1sUxNgLhP7B4",
    image="chutes/sglang:nightly-2026020801",
    concurrency=40,
    revision="7513b0fe16d6fde07018f36b0d562300eae142cd",
    node_selector=NodeSelector(
        gpu_count=4,
        include=["h200", "b200", "b300"],
    ),
    engine_args=(
        "--tool-call-parser minimax-m2 "
        "--reasoning-parser minimax "
        "--context-length 65536"
    ),
)

    