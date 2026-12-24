#!/usr/bin/env bash
# The three servers for the final question: finance, the research library, the stock market.
#   scripts/capstone.sh open     certificates for today, three servers, three doors
#   scripts/capstone.sh check    knock on every door: with a pass, without one, and with a stranger's
#   scripts/capstone.sh close    shut the doors; the data stays
# Run from the project folder, after scripts/fill.sh.
set -euo pipefail
SERVERS=(finance ip-library market-wire)
compose() { docker compose -f infra/compose/compose.yaml -f infra/compose/capstone.yaml "$@"; }

case "${1:-}" in
open)
  grep -q LARKSPUR_MARKET_KEY ~/.config/larkspur/larkspur.env || { echo "The key for the price vendor is missing (Lab 81)."; exit 1; }
  # The vendor's program gets its own key, and none of our other secrets.
  (umask 077; grep '^LARKSPUR_MARKET_KEY=' ~/.config/larkspur/larkspur.env >~/.config/larkspur/market.env)
  compose --profile ca --profile auth --profile limits --profile policy up -d --wait
  scripts/certs.sh today >/dev/null
  compose --profile lake --profile capstone up -d --build --wait --force-recreate prepare market-feed "${SERVERS[@]}"
  echo "Three doors are open: 8102 finance, 8103 ip-library, 8113 market-wire" ;;
check)
  for name in "${SERVERS[@]}"; do
    echo "== $name"
    uv run python scripts/check_secure.py "larkspur-$name-http"
  done ;;
close) compose --profile capstone stop market-feed "${SERVERS[@]}" ;;
*) sed -n '2,6s/^# *//p' "$0"; exit 1 ;;
esac
