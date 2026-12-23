#!/usr/bin/env bash
# Starts a second conversation inside a server's pod, over stdio:  scripts/in_cluster.sh finance
export KUBECONFIG="$HOME/.kube/larkspur-eu"
exec kubectl -n larkspur exec -i "deploy/$1" -c dataroom -- "larkspur-$1"
