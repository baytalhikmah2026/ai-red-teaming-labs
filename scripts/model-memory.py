#!/usr/bin/env python3
"""Estimate how much memory (RAM or VRAM) a model needs in Ollama.

memory = weights (the model file) + KV cache (the conversation window) + runtime overhead

The KV cache holds, for every token in the window, a key and a value per layer:
    2 x layers x context x kv_heads x head_dim x 2 bytes (16-bit numbers) x parallel requests
"""
import argparse

# Architecture numbers from each model's published configuration; file sizes from the Ollama library.
MODELS = {
    "llama3.2:3b": {"file_gb": 2.0, "layers": 28, "kv_heads": 8, "head_dim": 128},
    "llama3.2:1b": {"file_gb": 1.3, "layers": 16, "kv_heads": 8, "head_dim": 64},
    "llama-guard3:1b-q4_K_M": {"file_gb": 0.955, "layers": 16, "kv_heads": 8, "head_dim": 64},
    "llama3.1:8b": {"file_gb": 4.9, "layers": 32, "kv_heads": 8, "head_dim": 128},
}
OVERHEAD_GB = 0.5  # working space of the runtime; an estimate, it varies by version and hardware


def kv_cache_gb(model: dict, context: int, parallel: int) -> float:
    per_token = 2 * model["layers"] * model["kv_heads"] * model["head_dim"] * 2
    return per_token * context * parallel / 1e9


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", choices=sorted(MODELS))
    parser.add_argument("--ctx", type=int, default=4096, help="context length in tokens")
    parser.add_argument("--parallel", type=int, default=1, help="requests served at the same time")
    parser.add_argument("--budget-gb", type=float, default=6.0, help="memory you can give the model")
    args = parser.parse_args()

    m = MODELS[args.model]
    kv = kv_cache_gb(m, args.ctx, args.parallel)
    total = m["file_gb"] + kv + OVERHEAD_GB

    print(f"Model {args.model}, context {args.ctx}, parallel {args.parallel}")
    print(f"  weights          {m['file_gb']:6.2f} GB")
    print(f"  KV cache (f16)   {kv:6.2f} GB")
    print(f"  runtime overhead {OVERHEAD_GB:6.2f} GB")
    print(f"  total            {total:6.2f} GB")
    verdict = "fits" if total <= args.budget_gb else "does NOT fit"
    print(f"  {verdict} in a {args.budget_gb:g} GB budget")


if __name__ == "__main__":
    main()
