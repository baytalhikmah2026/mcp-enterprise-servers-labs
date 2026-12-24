#!/usr/bin/env bash
# A pass for a program, with the chip as a witness. Run from the project folder:
#   scripts/attest.sh start                     switch on the toolbox with its chip
#   scripts/attest.sh enrol                     trust this chip from now on: once, and by hand
#   scripts/attest.sh prove <program> <file>    measure the file, let the chip sign, and fetch a pass
#   scripts/attest.sh manifest                  fetch the manifest from the sealed desk's container
#   scripts/attest.sh keep                      a new pass for the sealed desk every four minutes
set -euo pipefail
compose() { docker compose --progress quiet -f infra/compose/compose.yaml --profile toolbox --profile verifier "$@"; }
verifier() { compose run --rm --no-deps -T verifier "$@"; }
FOLDER=var/attestation
mkdir -p "$FOLDER" var/questions

case "${1:-}" in
start) compose up -d --wait toolbox ;;
enrol)
  cp "$FOLDER/chip.pem" infra/attestation/chip.pem
  echo "From now on, we believe this chip: $(sha256sum <infra/attestation/chip.pem | cut -c1-16)..." ;;
prove)
  nonce=$(verifier challenge)
  fingerprint=$(sha256sum <"$3" | cut -d' ' -f1) # measured from outside, not by the program itself
  docker exec c5-toolbox /tools/chip.sh quote "$nonce" "$fingerprint"
  verifier appraise "$2" "$nonce" ;;
manifest) # from outside, past the program: it isn't asked, and it can't dress up
  docker cp -q c5-enclave:/app/sealed-desk.manifest "$FOLDER/sealed-desk.manifest" ;;
keep)
  while "$0" manifest && "$0" prove larkspur-sealed-desk "$FOLDER/sealed-desk.manifest"; do sleep 240; done ;;
*) sed -n '2,7s/^# *//p' "$0"; exit 1 ;;
esac
