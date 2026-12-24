#!/usr/bin/env bash
# Furnishes the house again: the companies' systems, a login for the vault, the library, the deal's files.
# Run from the project folder. It's safe to run it twice:  scripts/fill.sh
set -euo pipefail
mkdir -p var/notes var/audit var/outbox reports
docker compose -f infra/compose/compose.yaml --profile ai up -d --wait
scripts/systems.sh data vault vector blobs cache
# These two don't know each other, so they can work at the same time.
uv run --no-sync python scripts/load_ip_library.py >reports/fill-library.txt 2>&1 & library=$!
uv run --no-sync python scripts/load_deal_files.py >reports/fill-files.txt 2>&1 & files=$!
wait "$library" || { cat reports/fill-library.txt; exit 1; }
wait "$files" || { cat reports/fill-files.txt; exit 1; }
tail -qn 1 reports/fill-library.txt reports/fill-files.txt
