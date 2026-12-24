#!/usr/bin/env bash
# Prepares the vault: which database it looks after, which logins it may make, and who may ask for one.
# Our vault forgets everything when it stops, so run this after every start. Running it twice does no harm.
# Run from the project folder:  scripts/vault_setup.sh
set -euo pipefail
in_vault() { ${IN_VAULT:-docker exec -i c5-vault} "$@"; }
admin=${VAULT_ADMIN:-vault_admin} # each vault has its own login, because each one changes the password
in_postgres() { docker exec -i c5-postgres psql -qU postgres -d larkspur -v ON_ERROR_STOP=1; }

# 1. The vault's own login in Postgres. It may make new logins, and put them into three groups.
password=$(openssl rand -hex 16)
in_postgres <<END
SET client_min_messages = warning;
DROP ROLE IF EXISTS finance_app;
SELECT 'CREATE ROLE $admin LOGIN CREATEROLE' WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$admin') \gexec
ALTER ROLE $admin PASSWORD '$password';
GRANT finance_reader, finance_eraser, memory_writer, stock_keeper TO $admin WITH ADMIN OPTION;
END

# 2. The database engine: how to reach Postgres, and how a login is made and taken away.
in_vault sh -c 'vault secrets list | grep -q ^database/ || vault secrets enable database'
in_vault vault write database/config/larkspur \
  plugin_name=postgresql-database-plugin allowed_roles=finance-reader,finance-eraser,memory-writer,stock-keeper username=$admin password="$password" \
  connection_url='postgresql://{{username}}:{{password}}@postgres:5432/larkspur?sslmode=disable' \
  password_authentication=scram-sha-256
in_vault vault write -force database/rotate-root/larkspur # from now on, only the vault knows that password
in_vault vault write database/roles/finance-reader db_name=larkspur default_ttl=15m max_ttl=1h \
  creation_statements="$(<infra/vault/creation.sql)" revocation_statements="$(<infra/vault/revocation.sql)"
in_vault vault write database/roles/finance-eraser db_name=larkspur default_ttl=5m max_ttl=5m \
  creation_statements="$(sed s/finance_reader/finance_eraser/ infra/vault/creation.sql)" \
  revocation_statements="$(<infra/vault/revocation.sql)"
in_vault vault write database/roles/memory-writer db_name=larkspur default_ttl=15m max_ttl=1h \
  creation_statements="$(sed s/finance_reader/memory_writer/ infra/vault/creation.sql)" \
  revocation_statements="$(<infra/vault/revocation.sql)"
in_vault vault write database/roles/stock-keeper db_name=larkspur default_ttl=15m max_ttl=1h \
  creation_statements="$(sed s/finance_reader/stock_keeper/ infra/vault/creation.sql)" \
  revocation_statements="$(<infra/vault/revocation.sql)"
if [ -n "${IN_VAULT:-}" ]; then exit; fi # in the cluster, nobody needs the rest: pods show a pass instead

# 3. The finance server's own way in, good for a day.
in_vault sh -c 'vault auth list | grep -q ^approle/ || vault auth enable approle'
in_vault vault policy write finance-server - <infra/vault/finance-server.hcl
in_vault vault write auth/approle/role/finance-server token_policies=finance-server \
  token_ttl=20m token_max_ttl=1h secret_id_ttl=24h
umask 077
{
  echo "LARKSPUR_VAULT_ROLE_ID=$(in_vault vault read -field=role_id auth/approle/role/finance-server/role-id)"
  echo "LARKSPUR_VAULT_SECRET_ID=$(in_vault vault write -force -field=secret_id auth/approle/role/finance-server/secret-id)"
} >~/.config/larkspur/vault.env

# 4. Another way in, for scripts/forget.py. It fetches logins that may delete people, and no server has it.
echo 'path "database/creds/finance-eraser" { capabilities = ["read"] }' | in_vault vault policy write finance-eraser -
in_vault vault write auth/approle/role/finance-eraser token_policies=finance-eraser token_ttl=5m secret_id_ttl=24h
{
  echo "ROLE_ID=$(in_vault vault read -field=role_id auth/approle/role/finance-eraser/role-id)"
  echo "SECRET_ID=$(in_vault vault write -force -field=secret_id auth/approle/role/finance-eraser/secret-id)"
} >~/.config/larkspur/eraser.env

# 5. The memory server's way in. It fetches logins for the memories, and none for the finance tables.
in_vault vault policy write memory-server - <infra/vault/memory-server.hcl
in_vault vault write auth/approle/role/memory-server token_policies=memory-server \
  token_ttl=20m token_max_ttl=1h secret_id_ttl=24h
{
  echo "LARKSPUR_MEMORY_ROLE_ID=$(in_vault vault read -field=role_id auth/approle/role/memory-server/role-id)"
  echo "LARKSPUR_MEMORY_SECRET_ID=$(in_vault vault write -force -field=secret_id auth/approle/role/memory-server/secret-id)"
} >>~/.config/larkspur/vault.env

# 6. The inventory server's way in. It fetches logins for the warehouse, and none for anything else.
in_vault vault policy write inventory-server - <infra/vault/inventory-server.hcl
in_vault vault write auth/approle/role/inventory-server token_policies=inventory-server \
  token_ttl=20m token_max_ttl=1h secret_id_ttl=24h
{
  echo "LARKSPUR_INVENTORY_ROLE_ID=$(in_vault vault read -field=role_id auth/approle/role/inventory-server/role-id)"
  echo "LARKSPUR_INVENTORY_SECRET_ID=$(in_vault vault write -force -field=secret_id auth/approle/role/inventory-server/secret-id)"
} >>~/.config/larkspur/vault.env
echo "The vault is ready."
