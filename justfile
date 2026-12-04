# Halcyon task runner: type `just` to see every recipe.
set shell := ["bash", "-euo", "pipefail", "-c"]

# List the recipes
default:
    @just --list

# Check the VM and the cluster
preflight:
    bash scripts/preflight.sh

# Ask the model one question, straight through Ollama
ask prompt="Who are you?":
    kubectl -n models exec deploy/ollama -- ollama run llama3.2:3b "{{prompt}}"

# List the models Ollama has downloaded
models:
    kubectl -n models exec deploy/ollama -- ollama list

# Estimate a model's memory needs, e.g. just memory llama3.2:3b --ctx 8192
memory model="llama3.2:3b" *args="":
    python3 scripts/model-memory.py {{model}} {{args}}

# Show which models are loaded and where (CPU or GPU)
ps:
    kubectl -n models exec deploy/ollama -- ollama ps
