#!/usr/bin/env bash
# The copy of the finance database in the US.
#   scripts/second_site.sh open     start it, and let the rows come over (also every morning: the certificate is a day's one)
#   scripts/second_site.sh state    how many rows on each side, and how old the copy is
#   scripts/second_site.sh again    empty the copy, and fetch everything once more
#   scripts/second_site.sh close    stop it, in the right order
# Run from the project folder. The vault and the database in the EU have to be awake.
set -euo pipefail
DIR="$HOME/.config/larkspur"
ROOM=/var/lib/postgresql # where both databases keep their files
umask 077
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
eu() { docker exec -i c5-postgres psql -qAtU postgres -d larkspur -v ON_ERROR_STOP=1 "$@"; }
us() { docker exec -i c5-postgres-us psql -qAtU postgres -d larkspur -v ON_ERROR_STOP=1 "$@"; }
in_vault() { docker exec -i c5-vault "$@" >/dev/null; }

encrypted() { # the EU database shows a certificate from our CA, and the copy knows the CA
  docker exec -iu postgres c5-postgres sh -c "umask 077; cat >$ROOM/server.key" <infra/certs/out/postgres.key
  docker exec -iu postgres c5-postgres sh -c "cat >$ROOM/server.crt" <infra/certs/out/postgres.crt
  docker exec -iu postgres c5-postgres-us sh -c "cat >$ROOM/larkspur-ca.crt" <infra/certs/out/ca.crt
  printf "ALTER SYSTEM SET %s;\n" "ssl_cert_file = '$ROOM/server.crt'" "ssl_key_file = '$ROOM/server.key'" "ssl = on" | eu
  eu -c "SELECT pg_reload_conf()" >/dev/null
}

subscribe() {
  local password=$1 way
  way="host=postgres dbname=larkspur user=us_replicator password=$password sslmode=verify-full"
  # The last part: if a row rule ever hides something from us, we want an error, not an empty table.
  way="$way sslrootcert=$ROOM/larkspur-ca.crt options=-crow_security=off"
  if [ "$(us -c 'SELECT count(*) FROM pg_subscription')" = 0 ]; then
    echo "CREATE SUBSCRIPTION eu_rows CONNECTION '$way' PUBLICATION us_copy;" | us
  else
    echo "ALTER SUBSCRIPTION eu_rows CONNECTION '$way';" | us
  fi
}

wait_for_rows() { # the first copy takes a moment; every table has to say "r", for ready
  for _ in $(seq 60); do
    [ "$(us -c "SELECT count(*) FROM pg_subscription_rel WHERE srsubstate = 'r'")" = 4 ] && return
    sleep 1
  done
  echo "The rows aren't here yet. Ask the copy why:  docker logs --tail 20 c5-postgres-us"
  return 1
}

vault_role() { # the copy gets short-lived logins, too, from the same vault, but in a role of its own
  local password
  password=$(openssl rand -hex 16)
  us <<END
SELECT 'CREATE ROLE vault_admin LOGIN CREATEROLE' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'vault_admin') \gexec
ALTER ROLE vault_admin PASSWORD '$password';
GRANT finance_reader TO vault_admin WITH ADMIN OPTION;
END
  in_vault vault write database/config/larkspur-us plugin_name=postgresql-database-plugin allowed_roles=finance-reader-us \
    username=vault_admin password="$password" password_authentication=scram-sha-256 \
    connection_url='postgresql://{{username}}:{{password}}@postgres-us:5432/larkspur?sslmode=disable'
  in_vault vault write -force database/rotate-root/larkspur-us
  in_vault vault write database/roles/finance-reader-us db_name=larkspur-us default_ttl=15m max_ttl=1h \
    creation_statements="$(<infra/vault/creation.sql)" revocation_statements="$(<infra/vault/revocation.sql)"
  in_vault vault policy write finance-server - <infra/vault/finance-server.hcl
}

state() {
  local table
  for table in figures batches deliveries; do
    printf '%-11s EU %3s   US %3s\n' $table "$(eu -c "SELECT count(*) FROM finance.$table")" "$(us -c "SELECT count(*) FROM finance.$table")"
  done
  echo "The copy is $(us -c "SELECT round(extract(epoch FROM now() - beat)) FROM finance.heartbeat") seconds old."
}

case "${1:-}" in
open)
  [ -f "$DIR/postgres-us.env" ] || echo "POSTGRES_PASSWORD=$(openssl rand -hex 20)" >"$DIR/postgres-us.env"
  [ -f "$DIR/pacemaker.env" ] || echo "PGPASSWORD=$(openssl rand -hex 20)" >"$DIR/pacemaker.env"
  compose --profile second up -d --wait postgres-us
  eu <infra/postgres/08-heartbeat.sql
  eu <infra/postgres/09-border.sql
  encrypted
  password=$(openssl rand -hex 20) # a new one each time; it only ever stands inside the two databases
  printf "ALTER ROLE us_replicator PASSWORD '%s';\nALTER ROLE pacemaker PASSWORD '%s';\n" "$password" "$(sed 's/^PGPASSWORD=//' "$DIR/pacemaker.env")" | eu
  subscribe "$password"
  vault_role
  compose --profile second up -d heartbeat
  grep -q COPY_URL "$DIR/vault.env" || echo "LARKSPUR_POSTGRES_COPY_URL=postgresql://localhost:5433/larkspur" >>"$DIR/vault.env"
  wait_for_rows
  sleep 11 # until the pulse has come through once
  state ;;
state) state ;;
again)
  encrypted # a database that comes from a backup has forgotten its certificate
  way=$(us -c "SELECT subconninfo FROM pg_subscription")
  password=$(sed 's/.*password=\([0-9a-f]*\).*/\1/' <<<"$way")
  leave() { us -c "DROP SUBSCRIPTION IF EXISTS eu_rows" 2>/dev/null || { # the EU may have lost our bookmark
    us -c "ALTER SUBSCRIPTION eu_rows DISABLE" -c "ALTER SUBSCRIPTION eu_rows SET (slot_name = NONE)" -c "DROP SUBSCRIPTION eu_rows"; }; }
  leave
  us -c "TRUNCATE finance.figures, finance.batches, finance.deliveries, finance.heartbeat"
  subscribe "$password"
  wait_for_rows
  state ;;
close)
  # First give back the bookmark. Otherwise the EU would keep every change for us, until its disk is full.
  us -c "DROP SUBSCRIPTION IF EXISTS eu_rows"
  us -c "TRUNCATE finance.figures, finance.batches, finance.deliveries, finance.heartbeat"
  compose --profile second stop heartbeat postgres-us
  echo "The second site is closed, and the EU keeps nothing back for it." ;;
*) sed -n '2,7s/^# *//p' "$0"; exit 1 ;;
esac
