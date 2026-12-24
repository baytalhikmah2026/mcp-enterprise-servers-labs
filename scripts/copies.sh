#!/usr/bin/env bash
# Three copies of the data room behind one traffic warden (HAProxy).
#   scripts/copies.sh open     start everything, with fresh certificates
#   scripts/copies.sh who      which copy is awake, and how many calls it has had
#   scripts/copies.sh check    look for mistakes in haproxy.cfg, without starting anything
#   scripts/copies.sh reload   read haproxy.cfg and the certificates again, without dropping a call
#   scripts/copies.sh close    back to one data room
set -euo pipefail
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
COPIES="dataroom dataroom-2 dataroom-3"

case "${1:-}" in
open)
  mkdir -p var/notes var/audit var/outbox
  compose --profile ca --profile auth --profile limits --profile policy up -d --wait
  scripts/certs.sh today
  "$0" check
  compose --profile waf --profile copies up -d --build --wait --force-recreate prepare $COPIES partner-api balancer
  DATAROOM_BACKEND=https://balancer:8101 compose --profile waf up -d --wait --force-recreate --no-deps waf
  "$0" who ;;
who)
  curl -sSf "http://127.0.0.1:8404/;csv" |
    awk -F, '$1 == "copies" && $2 ~ /^copy/ {printf "%-8s %-12s %5d calls\n", $2, $18, $8}' ;;
check)
  compose --profile copies run --rm --no-deps -T balancer haproxy -c -q -f /usr/local/etc/haproxy/haproxy.cfg && echo "haproxy.cfg is fine" ;;
reload) docker kill --signal HUP c5-haproxy >/dev/null; echo "read again" ;;
close)
  compose --profile copies rm -sf dataroom-2 dataroom-3 balancer
  compose --profile waf up -d --wait --force-recreate --no-deps waf ;;
*) sed -n '2,7s/^# *//p' "$0"; exit 1 ;;
esac
