#!/usr/bin/env bash
# A suitcase for a room without internet.
#   scripts/suitcase.sh pack [ai]     outside: images, rules and documents, a list of everything, and our seal
#   scripts/suitcase.sh check         is the seal ours, and is everything in it just as we've packed it?
#   scripts/suitcase.sh open [ai]     inside: check first, then load, then start
# Run from the project folder.
set -euo pipefail
CASE=${CASE:-var/suitcase}
KEY="$HOME/.config/larkspur/cosign.key"
PUBLIC=infra/signing/cosign.pub # it must reach the room another way, never in the suitcase itself
AI=${2:+--profile $2}

# What's in the case, in a fixed order. The list and its seal can't be on the list.
contents() { (cd "$CASE" && find . ! -type d ! -name 'SHA256SUMS*' ! -path './ollama/*' | LC_ALL=C sort); }

pack() {
  rm -rf "$CASE" && mkdir -p "$CASE/scripts" "$CASE/ollama"
  cp -r infra/room/compose.yaml infra/room/mcp.json infra/regions policies dataroom compliance "$CASE"
  cp scripts/airgap_check.py scripts/call_tool.py "$CASE/scripts"
  local images
  images=$(docker compose -f infra/room/compose.yaml $AI config --images)
  echo "Packing:" $images
  docker save --platform "linux/$(docker version --format '{{.Server.Arch}}')" --output "$CASE/images.tar" $images
  # The model lies in Ollama's own storage, not in its image.
  [ -z "$AI" ] || docker exec c5-ollama tar -c -C /root/.ollama models >"$CASE/model.tar"
  contents | (cd "$CASE" && while read -r file; do sha256sum "$file"; done) >"$CASE/SHA256SUMS"
  COSIGN_PASSWORD=${COSIGN_PASSWORD:-$(cat "$KEY.password")} cosign sign-blob --yes --key "$KEY" \
    --signing-config infra/signing/offline.json --bundle "$CASE/SHA256SUMS.seal" "$CASE/SHA256SUMS" >/dev/null 2>&1
  echo "Packed and sealed: $(contents | wc -l | tr -d ' ') files, $(du -sh "$CASE" | cut -f1)"
}

check() {
  # First the seal on the list, then the files on the list, then: is there something that isn't on the list?
  cosign verify-blob --key "$PUBLIC" --rekor-threshold=0 --bundle "$CASE/SHA256SUMS.seal" "$CASE/SHA256SUMS" >/dev/null 2>&1 ||
    { echo "Stop: this list doesn't carry our seal."; return 1; }
  (cd "$CASE" && sha256sum --check --quiet SHA256SUMS) || { echo "Stop: something has been changed."; return 1; }
  diff <(cut -c67- "$CASE/SHA256SUMS") <(contents) || { echo "Stop: something is here that nobody has packed."; return 1; }
  echo "The seal is ours, and everything is as we've packed it."
}

open() {
  check
  docker load --quiet --input "$CASE/images.tar"
  if [ -n "$AI" ]; then # the folder for the model isn't on the list, so whatever lies in there goes out first
    rm -rf "$CASE/ollama" && mkdir "$CASE/ollama" && tar -x -C "$CASE/ollama" -f "$CASE/model.tar"
  fi
  # The notes in the room get a key of their own, a new one each time. Ours stays at home.
  ROOM_KEY=$(openssl rand -base64 32) docker compose -f "$CASE/compose.yaml" $AI up -d --wait
}

case "${1:-}" in
pack | check | open) "$1" ;;
*) sed -n '2,6p' "$0"; exit 1 ;;
esac
