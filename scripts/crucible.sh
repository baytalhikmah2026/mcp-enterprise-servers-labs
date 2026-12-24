#!/usr/bin/env bash
# A crowd at the three doors of the final question. Open them first: scripts/capstone.sh open
#   scripts/crucible.sh limits     with all our limits, as on a normal day
#   scripts/crucible.sh open       without the limits for one caller, to find out what the machine can do
#   LOAD_STEPS=1,5 LOAD_SECONDS=10 scripts/crucible.sh open      smaller steps, or shorter ones
set -euo pipefail
SERVERS=(finance ip-library market-wire)
files=(-f infra/compose/compose.yaml -f infra/compose/capstone.yaml)
team() { docker compose "${files[@]}" --profile lake --profile capstone up -d --wait --no-deps --no-build "${SERVERS[@]}" 2>/dev/null; }

case "${1:-}" in
limits) ;;
open)
  trap 'files=(-f infra/compose/compose.yaml -f infra/compose/capstone.yaml); team; echo "the limits are back"' EXIT # whatever happens
  files+=(-f load/capstone-no-limits.yaml)
  team ;;
*) sed -n '2,5s/^# *//p' "$0"; exit 1 ;;
esac

tokens='{}'
for name in "${SERVERS[@]}"; do
  tokens=$(jq --arg name "$name" --arg token "$(uv run python scripts/get_token.py "$name:read")" '.[$name] = $token' <<<"$tokens")
done
echo "the crowd is on its way"
# A failed call is a result here, no accident. So locust's own "1" at the end doesn't stop us.
LOAD_TOKENS=$tokens PYTHONPATH=src \
  uv run --group load locust -f load/capstone.py --headless --only-summary --loglevel ERROR | sed -n '/^ agents/,$p' || true
