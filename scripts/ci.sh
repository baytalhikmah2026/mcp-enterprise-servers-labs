#!/usr/bin/env bash
# Runs our pipeline on this computer, the way GitHub would.
#   scripts/ci.sh            everything
#   scripts/ci.sh -j test    only the tests
# Run from the project folder. It takes the files as they are now, committed or not.
set -euo pipefail
KEY="$HOME/.config/larkspur/cosign.key"
SHELF=localhost:5005/larkspur
COSIGN_KEY=$(cat "$KEY") COSIGN_PASSWORD=$(cat "$KEY.password") \
  act push -s COSIGN_KEY -s COSIGN_PASSWORD --var SHELF=$SHELF "$@"

if [ $# = 0 ]; then # the machine's own notes are gone with the machine, so we ask Docker for the seal's address
  mkdir -p reports
  docker image inspect "$SHELF:$(uv version --short)" --format '{{range .RepoDigests}}{{println .}}{{end}}' |
    grep "^$SHELF@" | head -1 | tee reports/image.txt
fi
