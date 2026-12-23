#!/usr/bin/env bash
# A place for Terraform's memory in our file store: its own bucket, its own key, and every old version kept. Run it once.
set -euo pipefail
DIR="$HOME/.config/larkspur"
BUCKET=terraform-state
umask 077
compose() { docker compose -f infra/compose/compose.yaml "$@"; }

if [ ! -f "$DIR/terraform.env" ]; then
  secret=$(openssl rand -hex 20)
  jq --arg secret "$secret" --arg bucket "$BUCKET" '.identities += [{
      name: "terraform", credentials: [{accessKey: "terraform", secretKey: $secret}],
      actions: ["Admin", "Read", "List", "Write"] | map(. + ":" + $bucket)}]' "$DIR/s3.json" >"$DIR/s3.json.new"
  cat "$DIR/s3.json.new" >"$DIR/s3.json" # keep the same file: the container is looking at it
  rm "$DIR/s3.json.new"
  printf 'AWS_ACCESS_KEY_ID=terraform\nAWS_SECRET_ACCESS_KEY=%s\n' "$secret" >"$DIR/terraform.env"
fi
compose --profile blobs up -d --force-recreate --wait seaweedfs
uv run python scripts/state_store.py setup
