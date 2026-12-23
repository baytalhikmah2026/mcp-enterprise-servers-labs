#!/usr/bin/env bash
# Opens the building for the day: services, fresh certificates, the data room behind its gate, and a check.
# Run from the project folder:  scripts/open_up.sh
set -euo pipefail
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
mkdir -p var/notes var/audit var/outbox
compose --profile ca --profile auth --profile limits --profile policy up -d --wait
scripts/certs.sh today
compose --profile waf up -d --build --wait --force-recreate prepare dataroom partner-api waf
uv run python scripts/check_secure.py
