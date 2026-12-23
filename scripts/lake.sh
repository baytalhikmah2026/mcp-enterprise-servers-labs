#!/usr/bin/env bash
# Opens the data lake for the day: the companies' systems, fresh certificates, our servers, and one door in front.
# Run from the project folder:  scripts/lake.sh
set -euo pipefail
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
mkdir -p var/notes var/audit var/outbox
scripts/systems.sh data vault vector blobs cache
compose --profile ca --profile auth --profile limits --profile ai up -d --wait
scripts/certs.sh today
compose --profile lake up -d --build --wait --force-recreate prepare finance ip-library blobs gateway waf-gateway
echo "The lake is open: https://localhost:8107/mcp"
