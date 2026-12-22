#!/usr/bin/env bash
# Make a small practice CA, and one certificate each for the data room and the agent.
# Usage, from the project folder:  scripts/make_dev_ca.sh [folder]      (default: infra/certs/out)
set -euo pipefail
OUT="${1:-infra/certs/out}"
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)

# macOS ships LibreSSL as `openssl`. It lacks options used below, so there the script runs in a container.
if openssl version | grep -q LibreSSL; then
  exec docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/scripts:/scripts:ro" -v "$OUT:/certs" \
    python:3.14-slim-trixie bash /scripts/make_dev_ca.sh /certs
fi
cd "$OUT"
umask 077  # only you may read the files made here

# 1. The CA: a private key, and a certificate the CA signs for itself.
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -keyout ca.key -out ca.crt \
  -days 30 -subj "/O=Orrinmoor Advisory/CN=Larkspur Practice CA" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" 2>/dev/null

issue() {  # issue <name> <serverAuth or clientAuth> [the addresses it is valid for]
  # 2. The owner makes a private key and a request ("please certify this name for me") ...
  openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -noenc -keyout "$1.key" -out "$1.csr" \
    -subj "/O=Orrinmoor Advisory/CN=$1" 2>/dev/null
  # 3. ... and the CA answers with a signed certificate that says who it is for, and for what.
  openssl x509 -req -in "$1.csr" -CA ca.crt -CAkey ca.key -days 7 -out "$1.crt" 2>/dev/null -extfile <(
    echo "basicConstraints=critical,CA:FALSE"
    echo "keyUsage=critical,digitalSignature"
    echo "extendedKeyUsage=$2"
    echo "subjectAltName=${3:-DNS:$1}"
    echo "subjectKeyIdentifier=hash"
    echo "authorityKeyIdentifier=keyid"
  )
  rm "$1.csr"
}

issue dataroom serverAuth "DNS:localhost,IP:127.0.0.1"
issue agent clientAuth
echo "ca, dataroom and agent are ready in $OUT"
