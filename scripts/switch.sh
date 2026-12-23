#!/usr/bin/env bash
# Who gets the visitors, blue or green?
#   scripts/switch.sh             who has them now
#   scripts/switch.sh green 10    10 of 100 calls go to green, the others stay
#   scripts/switch.sh green       all of them go to green
# Run from the project folder.
set -euo pipefail
export KUBECONFIG="$HOME/.kube/larkspur-eu"
ROUTE=infra/k8s/base/mesh.yaml
IMAGES=infra/k8s/overlays/eu/kustomization.yaml
share() { sed -n "s/.*name: dataroom-$1, port: 8101, weight: \([0-9]*\)}.*/\1/p" $ROUTE; }
write() { sed -i.old "$1" "$2" && rm "$2.old"; }

to=${1:-} part=${2:-100}
case "$to" in
blue) other=green ;;
green) other=blue ;;
*) echo "blue: $(share blue) of 100, green: $(share green) of 100" && exit ;;
esac

# Nobody is sent to a house that isn't ready.
kubectl -n larkspur rollout status "deployment/dataroom-$to" --timeout=60s
write "s/\(dataroom-$to, port: 8101, weight: \)[0-9]*/\1$part/; s/\(dataroom-$other, port: 8101, weight: \)[0-9]*/\1$((100 - part))/" $ROUTE
kubectl -n larkspur apply -f $ROUTE | grep httproute
if [ "$part" = 100 ]; then # the move is complete: the jobs copy and the finance server follow at the next deploy.sh
  digest=$(sed -n "/name: larkspur-$to$/,/digest:/s/.*digest: //p" $IMAGES)
  write "/name: larkspur$/,/digest:/s/digest: .*/digest: $digest/" $IMAGES
fi
echo "blue: $(share blue) of 100, green: $(share green) of 100"
