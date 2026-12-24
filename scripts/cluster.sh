#!/usr/bin/env bash
# The cluster, from nothing to ready and back again.
#   scripts/cluster.sh up       build it, or bring it to what the files say
#   scripts/cluster.sh books    copy the logbooks and notes out of the cluster, into var/cluster
#   scripts/cluster.sh down     the same, and then take the cluster away; the state and the images stay
#   scripts/cluster.sh tf ...   any Terraform command, with our keys:  scripts/cluster.sh tf cluster plan
# For the second site, put REGION=us in front:  REGION=us scripts/cluster.sh up
# Run from the project folder.
set -euo pipefail
export REGION=${REGION:-eu}
NAME=c5-$REGION
export KUBECONFIG="$HOME/.kube/larkspur-$REGION"
export TF_VAR_region=$REGION
export TF_VAR_project="${TF_VAR_project:-$PWD}"
TF_VAR_vault_root=$(sed 's/^[^=]*=//' "$HOME/.config/larkspur/vault-root.env") && export TF_VAR_vault_root
compose() { docker compose -f infra/compose/compose.yaml "$@"; }
tf() { # each site has its own values, its own notebook in the file store, and its own working folder
  (
    if [ "$REGION" != eu ]; then
      export TF_DATA_DIR=.terraform/site-$REGION TF_CLI_ARGS_init="-backend-config=key=$REGION/$1.tfstate"
    fi
    if [ "$1" = cluster ]; then
      for what in plan apply destroy; do export "TF_CLI_ARGS_$what=-var-file=$REGION.tfvars"; done
    fi
    terraform -chdir="infra/terraform/$1" "${@:2}"
  )
}
join() { docker network connect "$1" "$2" 2>/dev/null || true; } # it may be there already

platform() { # what our floor needs from the building: the mesh
  local routes=https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.7.1/standard-install.yaml
  kubectl get crd httproutes.gateway.networking.k8s.io >/dev/null 2>&1 || kubectl apply --server-side -f $routes
  tf platform init -input=false >/dev/null
  tf platform apply -input=false -auto-approve
}
certificates() { # fresh ones for today. In here, only the front door needs one
  scripts/certs.sh today
  kubectl apply -f infra/k8s/base/namespace.yaml
  secret certs-waf --from-file=infra/certs/out/{waf.crt,waf.key,ca.crt,chain.crl}
  kubectl -n larkspur delete secret larkspur-env certs-dataroom --ignore-not-found # the vault brings our keys, the mesh encrypts the lines
}
books() {
  local out; out=var/cluster/$(date +%Y-%m-%d_%H-%M-%S)
  mkdir -p "$out"
  docker exec $NAME-control-plane sh -c 'cd /var/local-path-provisioner/*_larkspur_records && tar -cf - .' | tar -xf - -C "$out" || return 1
  echo "The logbooks are in $out"
}
secret() { # make it, or replace it
  kubectl -n larkspur create secret generic "$@" --dry-run=client -o yaml | kubectl apply -f -
}

second_site() { # small: the mesh, one data room, one guard. No vault, no meter, and nobody from the EU's inner network
  compose --profile ca --profile auth --profile blobs --profile registry up -d --wait
  tf cluster init -input=false >/dev/null
  tf cluster apply -input=false -auto-approve
  join c5-border $NAME-control-plane # the only place where both sites meet: the sign-in office is there
  join kind c5-registry              # and the shelf with our images
  kubectl wait --for=condition=Ready node --all --timeout=120s
  platform
  certificates
  # A key of its own for the notes. What's written here can't be opened at home, and the other way round.
  kubectl -n larkspur get secret notes-key >/dev/null 2>&1 ||
    kubectl -n larkspur create secret generic notes-key --from-literal=key="$(openssl rand -base64 32)"
  scripts/deploy.sh
}

set -a && . "$HOME/.config/larkspur/terraform.env" && set +a # the key to Terraform's memory

case "${1:-}" in
up)
  if [ "$REGION" != eu ]; then second_site; exit; fi
  # Inside the cluster live our servers. The companies' systems stay where they are, in Compose.
  compose --profile waf --profile lake stop waf waf-gateway >/dev/null 2>&1 # they use the same two doors
  compose --profile ca --profile auth --profile limits --profile blobs --profile registry --profile data up -d --wait
  tf cluster init -input=false >/dev/null
  tf cluster apply -input=false -auto-approve
  join c5-internal $NAME-control-plane # now pods can find keycloak, valkey and the others by name
  join kind c5-registry                # and the cluster can find our images
  kubectl wait --for=condition=Ready node --all --timeout=120s
  platform
  scripts/vault_cluster.sh
  compose up -d prepare partner-api # the partner's stand-in isn't ours, so it stays outside
  certificates
  kubectl -n larkspur rollout restart deployment 2>/dev/null || true # running programs still have yesterday's certificates
  kubectl kustomize --load-restrictor LoadRestrictionsNone infra/k8s/cockpit | kubectl apply -f -
  scripts/deploy.sh ;;
books)
  books ;;
down)
  if docker exec $NAME-control-plane sh -c 'ls -d /var/local-path-provisioner/*_larkspur_records' >/dev/null 2>&1; then
    books || { echo "The logbooks couldn't be saved, so the cluster stays. Try again."; exit 1; }
  else
    echo "No logbooks to save."
  fi
  tf cluster destroy -input=false -auto-approve ;;
tf)
  tf "${@:2}" ;;
*) sed -n '2,7p' "$0"; exit 1 ;;
esac
