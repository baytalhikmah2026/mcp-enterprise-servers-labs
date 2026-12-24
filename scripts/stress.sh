#!/usr/bin/env bash
# A crowd of agents at our own data room. Start the three copies first: scripts/copies.sh open
#   scripts/stress.sh limits     with all our limits, as on a normal day
#   scripts/stress.sh open       without the limits for one caller, to find out what the machine can do
set -euo pipefail
files="-f infra/compose/compose.yaml"
team() { docker compose $files --profile waf --profile copies up -d --wait --no-deps --no-build dataroom dataroom-2 dataroom-3 2>/dev/null; }

case "${1:-}" in
limits) ;;
open)
  files="$files -f load/no-limits.yaml"
  trap 'files="-f infra/compose/compose.yaml"; team; echo "the limits are back"' EXIT # whatever happens
  team; sleep 15 ;; # until the warden trusts the new ones
*) sed -n '2,4s/^# *//p' "$0"; exit 1 ;;
esac
echo "the crowd is on its way"
LOAD_TOKEN=$(uv run python scripts/get_token.py) PYTHONPATH=src \
  uv run --group load locust -f load/locustfile.py --headless --only-summary --loglevel ERROR | sed -n '/^ agents/,$p'
