#!/usr/bin/env bash
# Prepares the vault in the cluster: the keys, the database logins, and which pod may have what.
# It forgets everything when it stops, so scripts/cluster.sh up runs this every time.
set -euo pipefail
export IN_VAULT="kubectl -n vault exec -i vault-0 --" VAULT_ADMIN=vault_cluster
in_vault() { $IN_VAULT "$@"; }
kubectl -n vault wait --for=condition=Ready pod --all --timeout=180s

# 1. The database logins: the same as in Compose.
scripts/vault_setup.sh

# 2. The data room's own keys. They go through a pipe, so they never stand in a list of commands.
set -a && . "$HOME/.config/larkspur/larkspur.env" && set +a
printf '{"LARKSPUR_SERVER_SECRET": "%s", "LARKSPUR_NOTES_KEY": "%s", "LARKSPUR_NOTES_KEY_OLD": "%s"}' \
  "$LARKSPUR_SERVER_SECRET" "$LARKSPUR_NOTES_KEY" "${LARKSPUR_NOTES_KEY_OLD:-}" |
  in_vault vault kv put secret/larkspur/dataroom - >/dev/null

# 3. Who may have what. A pod shows its pass, and the vault asks Kubernetes whether it's real.
in_vault sh -c 'vault auth list | grep -q ^kubernetes/ || vault auth enable kubernetes'
in_vault vault write auth/kubernetes/config kubernetes_host=https://kubernetes.default.svc
for who in dataroom finance; do
  in_vault vault policy write $who-server - <infra/vault/$who-server.hcl
  in_vault vault write auth/kubernetes/role/$who bound_service_account_names=$who \
    bound_service_account_namespaces=larkspur audience=vault token_policies=$who-server token_ttl=10m
done
echo "The vault in the cluster is ready."
