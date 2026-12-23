#!/usr/bin/env bash
# The chip in our toolbox: a TPM made of software. It has a key that never comes out, and registers that nobody can simply set.
#   chip.sh start                          switch it on (this is what the container does)
#   chip.sh quote <nonce> <fingerprint>    take in a fingerprint, and sign what the register holds now
set -euo pipefail
export TPM2TOOLS_TCTI="swtpm:host=localhost,port=2321"
KEY=0x81010002 # the place in the chip where its signing key lives
OUT=/evidence

case "${1:-}" in
start)
  swtpm socket --tpm2 --tpmstate dir=/state --flags not-need-init,startup-clear --daemon \
    --server type=tcp,port=2321 --ctrl type=tcp,port=2322
  if ! tpm2_readpublic -c $KEY >/dev/null 2>&1; then # its very first day: make the key and keep it in the chip
    cd /tmp
    tpm2_createek -G rsa -c ek.ctx -u ek.pub
    tpm2_flushcontext -t # the chip has room for three things at a time, so we clear the table after each step
    tpm2_createak -C ek.ctx -c ak.ctx -G rsa -s rsassa -g sha256 >/dev/null
    tpm2_flushcontext -t
    tpm2_evictcontrol -C o -c ak.ctx $KEY >/dev/null
    tpm2_flushcontext -t
  fi
  tpm2_readpublic -c $KEY -f pem -o $OUT/chip.pem >/dev/null
  echo "The chip is ready."
  exec sleep infinity ;;
quote)
  tpm2_pcrreset 16                  # register 16 is meant for practice, so we may empty it
  tpm2_pcrextend "16:sha256=$3"
  tpm2_quote -c $KEY -l sha256:16 -q "$2" -g sha256 -m $OUT/quote.msg -s $OUT/quote.sig -o $OUT/quote.pcrs >/dev/null ;;
*) sed -n '2,4s/^# *//p' "$0"; exit 1 ;;
esac
