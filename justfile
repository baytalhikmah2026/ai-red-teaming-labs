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
