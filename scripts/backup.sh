#!/usr/bin/env bash
# Backups, and the way back.
#   scripts/backup.sh make                      everything, into var/backup/<day-time>; older than 7 days goes away
#   scripts/backup.sh check [folder]            is the seal ours, and can the database really be read from it?
#   scripts/backup.sh restore database [time]   up to the last archived minute, or up to a time like "2026-12-24 14:02:00+00"
#   scripts/backup.sh restore files|library     the state of that night
# Run from the project folder. The newest backup counts, unless you set BACKUP=<folder>.
set -euo pipefail
ROOM=var/backup
KEY="$HOME/.config/larkspur/cosign.key"
PG=/there/19/docker # where Postgres 19 keeps its files, seen from the helper container below
umask 077
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
newest() { find "$ROOM" -mindepth 1 -maxdepth 1 -type d -name '20*' | sort | tail -1; }
in_volume() { # a small helper container, with one volume in its hands
  docker run --rm -i --network none -v "$1:/there" --entrypoint sh postgres:19.0 -c "$2"
}
asleep() { [ -z "$(docker ps -q --filter "name=^$1\$")" ]; }

cold() { # name of the backup, container, volume: a store that writes can't be copied, so it sleeps for a moment
  local awake=yes
  asleep "$2" && awake=
  [ -z "$awake" ] || docker stop "$2" >/dev/null
  in_volume "$3" "tar -cz -C /there ." >"$CASE/$1.tar.gz"
  [ -z "$awake" ] || docker start "$2" >/dev/null
}

make() {
  CASE=$ROOM/$(date -u +%Y-%m-%d-%H%M%S)
  mkdir -p "$CASE"
  docker exec c5-postgres pg_basebackup -U postgres -D - -Ft -X fetch -c fast | gzip >"$CASE/database.tar.gz"
  for one in files:c5-seaweedfs:c5-seaweedfs-data library:c5-milvus:c5-milvus-data; do
    IFS=: read -r name container volume <<<"$one"
    if docker volume inspect "$volume" >/dev/null 2>&1; then cold "$name" "$container" "$volume"; fi
  done
  tar -czf "$CASE/logbooks.tar.gz" var/audit compliance
  # Our secrets, locked with a password that isn't on this computer. Without it, the box is worth nothing.
  PASSPHRASE=${PASSPHRASE:-$(read -rsp "A password for the box with the secrets: " word && echo "$word")}
  tar -cz -C "$HOME/.config" larkspur | PASSPHRASE=$PASSPHRASE openssl enc -aes-256-cbc -pbkdf2 -iter 600000 \
    -pass env:PASSPHRASE -out "$CASE/secrets.box"
  (cd "$CASE" && sha256sum ./*.gz secrets.box >SHA256SUMS)
  COSIGN_PASSWORD=$(cat "$KEY.password") cosign sign-blob --yes --key "$KEY" --signing-config infra/signing/offline.json \
    --bundle "$CASE/SHA256SUMS.seal" "$CASE/SHA256SUMS" >/dev/null 2>&1
  # Seven days, then a backup has to go. Otherwise it remembers people whom we've promised to forget.
  find "$ROOM" -mindepth 1 -maxdepth 1 -type d -name '20*' -mtime +7 -exec rm -r {} +
  docker exec c5-postgres find /wal -name '*.gz' -mtime +7 -delete
  echo
  du -h "$CASE"/*
}

check() {
  local case=${1:-$(newest)}
  cosign verify-blob --key infra/signing/cosign.pub --rekor-threshold=0 --bundle "$case/SHA256SUMS.seal" "$case/SHA256SUMS" \
    >/dev/null 2>&1 || { echo "Stop: this backup doesn't carry our seal."; return 1; }
  (cd "$case" && sha256sum --check --quiet SHA256SUMS) || { echo "Stop: something has been changed."; return 1; }
  docker run --rm -i --network none --tmpfs /try:mode=777 --entrypoint sh postgres:19.0 -c \
    'tar -xz -C /try && pg_verifybackup --no-parse-wal --quiet /try' <"$case/database.tar.gz" ||
    { echo "Stop: Postgres can't read this backup."; return 1; }
  echo "$case: our seal, unchanged, and Postgres can read it."
}

restore_database() {
  local until=${1:-}
  [[ "$until" =~ ^[0-9:+\ -]*$ ]] || { echo "A time looks like this: 2026-12-24 14:02:00+00"; return 1; }
  check "$CASE"
  compose --profile data rm -sf postgres >/dev/null 2>&1
  if docker volume inspect c5-postgres-data >/dev/null 2>&1; then docker volume rm c5-postgres-data >/dev/null; fi
  compose --profile data create postgres 2>/dev/null # makes the empty volume again
  in_volume c5-postgres-data "set -e; mkdir -p $PG; tar -xz -C $PG" <"$CASE/database.tar.gz"
  # The diary tells the database what has happened since then. Certificates are a day's business: they come back later.
  in_volume c5-postgres-data "set -e; cd $PG
    sed -i '/^ssl/d;/^restore_command/d;/^recovery_target/d' postgresql.auto.conf
    echo \"restore_command = 'gunzip </wal/%f.gz >%p'\" >>postgresql.auto.conf
    [ -z '$until' ] || printf \"recovery_target_time = '%s'\nrecovery_target_action = 'promote'\n\" '$until' >>postgresql.auto.conf
    touch recovery.signal; chown -R postgres:postgres /there; chmod 700 ."
  compose --profile data up -d postgres 2>/dev/null
  for _ in $(seq 240); do
    [ "$(docker exec c5-postgres psql -h localhost -U postgres -Atc 'SELECT pg_is_in_recovery()' 2>/dev/null)" = f ] && break
    sleep 0.5
  done
  docker exec c5-postgres psql -qU postgres -c "ALTER SYSTEM RESET restore_command" \
    -c "ALTER SYSTEM RESET recovery_target_time" -c "ALTER SYSTEM RESET recovery_target_action"
  echo "The database is back."
}

restore_cold() { # name, container, volume
  check "$CASE"
  docker stop "$2" >/dev/null
  in_volume "$3" "find /there -mindepth 1 -delete; tar -xz -C /there" <"$CASE/$1.tar.gz"
  docker start "$2" >/dev/null
  echo "$1: the state of ${CASE##*/}"
}

case "${1:-} ${2:-}" in
"make ") make ;;
"check "*) check "${2:-}" ;;
"restore database") CASE=${BACKUP:-$(newest)}; restore_database "${3:-}" ;;
"restore files") CASE=${BACKUP:-$(newest)}; restore_cold files c5-seaweedfs c5-seaweedfs-data ;;
"restore library") CASE=${BACKUP:-$(newest)}; restore_cold library c5-milvus c5-milvus-data ;;
*) sed -n '2,7s/^# *//p' "$0"; exit 1 ;;
esac
