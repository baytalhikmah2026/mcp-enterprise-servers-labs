#!/usr/bin/env bash
# Starts the companies' systems that you name, and stops the others, so your computer has room to breathe.
# Run from the project folder:  scripts/systems.sh data vault
set -euo pipefail
ALL=(data vault vector pinecone blobs graph stream cache)
compose() { docker compose -f infra/compose/compose.yaml "$@"; }

start=() stop=()
for name in "${ALL[@]}"; do
  if [[ " $* " == *" $name "* ]]; then start+=(--profile "$name"); else stop+=(--profile "$name"); fi
done
[ ${#start[@]} -gt 0 ] || { echo "Which ones? Choose from: ${ALL[*]}"; exit 1; }
[ ${#stop[@]} -eq 0 ] || compose "${stop[@]}" stop
compose "${start[@]}" up -d --wait
if [[ " $* " == *" vault "* ]]; then scripts/vault_setup.sh; fi # it has forgotten everything
