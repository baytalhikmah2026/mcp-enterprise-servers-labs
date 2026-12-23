#!/usr/bin/env bash
# From source code to a sealed image on our own shelf (c5-registry).
#   scripts/image.sh key                    once: the seal, a key pair for signing
#   scripts/image.sh ship                   build, put on the shelf, list the parts, look for known holes, seal
#   scripts/image.sh check <image@digest>   is it really ours, and nobody has changed it?
# Run from the project folder.
set -euo pipefail
SHELF=${SHELF:-localhost:5005/larkspur}
KEY="$HOME/.config/larkspur/cosign.key"
PUBLIC=infra/signing/cosign.pub
OFFLINE=infra/signing/offline.json # don't write into Sigstore's public log
export GRYPE_CHECK_FOR_APP_UPDATE=false SYFT_CHECK_FOR_APP_UPDATE=false

say() { printf '\n== %s\n' "$*"; }

check() {
  cosign verify --key "$PUBLIC" --rekor-threshold=0 "$1" >/dev/null 2>&1 &&
    cosign verify-attestation --key "$PUBLIC" --rekor-threshold=0 --type spdxjson "$1" >/dev/null 2>&1 ||
    { echo "Not ours, or changed: $1"; return 1; }
  echo "Ours, unchanged, with its list of parts: $1"
}

case "${1:-}" in
key)
  [ -f "$KEY" ] && { echo "You have a seal already: $KEY"; exit; }
  mkdir -p infra/signing
  (umask 077 && openssl rand -hex 20 >"$KEY.password")
  COSIGN_PASSWORD=$(cat "$KEY.password") cosign generate-key-pair --output-key-prefix "${KEY%.key}" 2>/dev/null
  mv "${KEY%.key}.pub" "$PUBLIC"
  cosign signing-config create --out "$OFFLINE"
  echo "The key stays in $KEY. Its public half is $PUBLIC." ;;
ship)
  name=$SHELF:$(uv version --short)
  say "Build and put on the shelf: $name"
  docker build --quiet --tag "$name" . >/dev/null
  docker push --quiet "$name" >/dev/null
  digest=$(docker image inspect "$name" --format '{{range .RepoDigests}}{{println .}}{{end}}' | grep "^$SHELF@" | head -1)
  mkdir -p reports
  say "What's inside: reports/larkspur.spdx.json"
  syft scan --quiet "registry:$digest" --output spdx-json=reports/larkspur.spdx.json
  say "Known holes with a cure, the worst first"
  grype --quiet sbom:reports/larkspur.spdx.json --only-fixed --fail-on high --sort-by severity
  say "Seal"
  export COSIGN_PASSWORD=${COSIGN_PASSWORD:-$(cat "$KEY.password")}
  cosign sign --yes --key "$KEY" --signing-config "$OFFLINE" "$digest" 2>/dev/null
  cosign attest --yes --key "$KEY" --signing-config "$OFFLINE" --type spdxjson \
    --predicate reports/larkspur.spdx.json "$digest" 2>/dev/null
  check "$digest"
  echo "$digest" >reports/image.txt ;;
check) check "$2" ;;
*) sed -n '2,6p' "$0"; exit 1 ;;
esac
