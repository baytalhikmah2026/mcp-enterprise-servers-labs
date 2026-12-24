#!/usr/bin/env bash
# Empties the house before a new start, along a list. What isn't on the list isn't touched.
#   scripts/reset.sh          only shows what would go and what stays
#   scripts/reset.sh --yes    does it
# Run from the project folder.
set -euo pipefail

# What goes: scripts/fill.sh or the next start makes it again.
GOES=(c5-postgres-data c5-postgres-wal c5-postgres-us-data c5-milvus-data c5-neo4j-data c5-loki-data c5-waf-certs)
# What stays, and why. Nobody can make these again, or only with a lot of patience.
STAYS=(
  "c5-ollama-data|the models: several GB to download"
  "c5-registry-data|our sealed images"
  "c5-seaweedfs-data|Terraform's notebook lives next to the deal's files"
  "c5-step-ca-data|the CA: every pass in the house comes from it"
  "c5-toolbox-state|the chip's key: the judge knows this chip"
)
FOLDERS=(notes outbox questions edge office pinecone profiles) # in var/. They're only moved, into var/attic
compose() { docker compose -f infra/compose/compose.yaml --profile "*" "$@"; }

echo "Goes:"
for volume in "${GOES[@]}"; do
  if docker volume inspect "$volume" >/dev/null 2>&1; then echo "  $volume"; fi
done
for folder in "${FOLDERS[@]}"; do
  if [ -d "var/$folder" ]; then echo "  var/$folder (into the attic)"; fi
done
echo "Stays:"
for one in "${STAYS[@]}"; do printf '  %-20s %s\n' "${one%%|*}" "${one#*|}"; done
printf '  %-20s %s\n' var/audit "the logbooks: nobody may empty these, not even you" var/backup "the backups"

[ "${1:-}" = --yes ] || { echo; echo "Nothing has happened yet. If you mean it: scripts/reset.sh --yes"; exit; }

echo
if [ -n "$(docker ps -aq --filter "name=^c5-.*control-plane$")" ]; then
  echo "Stop: a cluster is still there. Terraform has to take it down:  scripts/cluster.sh down"
  exit 1
fi
scripts/backup.sh check || exit 1
[ -n "$(find var/backup -mindepth 1 -maxdepth 1 -name '20*' -mtime -1)" ] || {
  echo "Stop: the newest backup is older than a day. First:  scripts/backup.sh make"
  exit 1
}
uv run python scripts/audit.py seal

compose down --remove-orphans 2>/dev/null # without -v: that would also take what stays
for volume in "${GOES[@]}"; do
  if docker volume inspect "$volume" >/dev/null 2>&1; then docker volume rm "$volume" >/dev/null; fi
done
attic=var/attic/$(date -u +%Y-%m-%d-%H%M%S)
mkdir -p "$attic"
for folder in "${FOLDERS[@]}"; do
  if [ -d "var/$folder" ]; then mv "var/$folder" "$attic/"; fi
done
mkdir -p var/notes var/audit var/outbox
echo "The house is empty. Your folders are in $attic."
