#!/usr/bin/env bash
# Brings the cluster to what our files say. With an image, that image goes into the resting house first.
#   scripts/deploy.sh [image@digest]
# For the second site:  REGION=us scripts/deploy.sh [image@digest]
# Run from the project folder.
set -euo pipefail
REGION=${REGION:-eu}
export KUBECONFIG="$HOME/.kube/larkspur-$REGION"
PLACE=infra/k8s/overlays/$REGION

if [ $# -gt 0 ] && [ "$REGION" != eu ]; then # one house only: it changes in place
  scripts/image.sh check "$1"
  sed -i.old "s/digest: .*/digest: ${1#*@}/" $PLACE/kustomization.yaml && rm $PLACE/kustomization.yaml.old
elif [ $# -gt 0 ]; then
  scripts/image.sh check "$1" # no seal, no entry
  resting=$(sed -n 's/.*name: dataroom-\([a-z]*\), port: 8101, weight: 0}.*/\1/p' infra/k8s/base/mesh.yaml)
  [ -n "$resting" ] || { echo "Both houses have visitors. Finish the move first: scripts/switch.sh"; exit 1; }
  sed -i.old "/name: larkspur-$resting$/,/digest:/s/digest: .*/digest: ${1#*@}/" $PLACE/kustomization.yaml
  rm $PLACE/kustomization.yaml.old
  echo "It goes to $resting, where nobody is visiting."
fi
for digest in $(sed -n 's/.*digest: //p' $PLACE/kustomization.yaml | sort -u); do
  scripts/image.sh check "localhost:5005/larkspur@$digest"
done
# Our rules live outside of infra/k8s, in one place for Compose and cluster, so kustomize must be allowed to fetch them.
kubectl kustomize --load-restrictor LoadRestrictionsNone "$PLACE" | kubectl apply -f -
for name in $(kubectl -n larkspur get deployment -o name); do
  kubectl -n larkspur rollout status "$name" --timeout=180s
done
