#!/usr/bin/env bash
# The cluster, from nothing to ready and back again.
#   scripts/cluster.sh up       build it, or bring it to what the files say
#   scripts/cluster.sh down     take it away; the state and the images stay
#   scripts/cluster.sh tf ...   any Terraform command, with our keys:  scripts/cluster.sh tf cluster plan
# Run from the project folder.
set -euo pipefail
NAME=c5-eu
export KUBECONFIG="$HOME/.kube/larkspur-eu"
export TF_VAR_project="${TF_VAR_project:-$PWD}"
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
tf() { terraform -chdir="infra/terraform/$1" "${@:2}"; }
join() { docker network connect "$1" "$2" 2>/dev/null || true; } # it may be there already

set -a && . "$HOME/.config/larkspur/terraform.env" && set +a # the key to Terraform's memory

case "${1:-}" in
up)
  # Inside the cluster live our servers. The companies' systems stay where they are, in Compose.
  compose --profile waf --profile lake stop waf waf-gateway >/dev/null 2>&1 # they use the same two doors
  compose --profile ca --profile auth --profile limits --profile blobs --profile registry up -d --wait
  tf cluster init -input=false >/dev/null
  tf cluster apply -input=false -auto-approve
  join c5-internal $NAME-control-plane # now pods can find keycloak, valkey and the others by name
  join kind c5-registry                # and the cluster can find our images
  kubectl wait --for=condition=Ready node --all --timeout=120s ;;
down)
  tf cluster destroy -input=false -auto-approve ;;
tf)
  tf "${@:2}" ;;
*) sed -n '2,6p' "$0"; exit 1 ;;
esac
