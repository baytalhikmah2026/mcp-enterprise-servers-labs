#!/usr/bin/env bash
# Brings a sealed image into the cluster:  scripts/deploy.sh [image@digest]    (without one: the last one we shipped)
# Run from the project folder.
set -euo pipefail
export KUBECONFIG="$HOME/.kube/larkspur-eu"
PLACE=infra/k8s/overlays/eu
image=${1:-$(cat reports/image.txt)}

scripts/image.sh check "$image" # no seal, no entry
sed -i.old "s/digest: .*/digest: ${image#*@}/" "$PLACE/kustomization.yaml" && rm "$PLACE/kustomization.yaml.old"
# Our rules live outside of infra/k8s, in one place for Compose and cluster, so kustomize must be allowed to fetch them.
kubectl kustomize --load-restrictor LoadRestrictionsNone "$PLACE" | kubectl apply -f -
for name in $(kubectl -n larkspur get deployment -o name); do
  kubectl -n larkspur rollout status "$name" --timeout=180s
done
