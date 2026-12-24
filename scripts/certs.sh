#!/usr/bin/env bash
# The counter of our ID office: certificates from the project's own CA (c5-step-ca).
#   scripts/certs.sh setup                  once, after the CA's first start
#   scripts/certs.sh today                  a working day's certificates for our servers, the WAF and the agent
#   scripts/certs.sh issue <name> [time]    a new certificate (8h, unless you say 5m or 1h)
#   scripts/certs.sh renew <name>           a fresh one in exchange for one that is still valid
#   scripts/certs.sh revoke <name>          take a certificate back
#   scripts/certs.sh crl                    fetch the current revocation list
#   scripts/certs.sh backup                 save the CA's keys and settings outside the project
set -euo pipefail
OUT=infra/certs/out
CA=https://localhost:9000
SERVERS="dataroom finance ip-library blobs plant-stream gateway memory numbers-desk sealed-desk deal-desk balancer market-wire inventory plant-control edge office postgres" # our own servers, and a doorbell
OPENSSL_IMAGE=owasp/modsecurity-crs:4.31.0-nginx-202612200312 # the WAF's image has openssl inside
BACKUP="$HOME/.config/larkspur/ca-backup.tar.gz"
in_ca() { docker exec -i c5-step-ca "$@"; }
umask 077  # only you may read the files made here
mkdir -p "$OUT"
trap 'rm -f "$OUT"/*.new' EXIT  # nothing half-finished stays behind

issue() {
  local name=$1 addresses="DNS:$1"
  [ "$name" = waf ] && addresses="DNS:localhost,IP:127.0.0.1"
  [[ " $SERVERS " == *" $name "* ]] && addresses="DNS:$name,DNS:localhost,IP:127.0.0.1"
  # The key is made here and stays here. Only the request goes to the CA.
  openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout "$OUT/$name.key.new" \
    -subj "/CN=$name" -addext "subjectAltName=$addresses" 2>/dev/null |
    in_ca step ca sign --not-after "${2:-8h}" --provisioner admin \
      --provisioner-password-file secrets/password --force /dev/stdin /dev/stdout 2>/dev/null >"$OUT/$name.crt.new"
  mv "$OUT/$name.key.new" "$OUT/$name.key"
  mv "$OUT/$name.crt.new" "$OUT/$name.crt"
}

root_list() {
  # The root CA's own list, good for a year. It's empty: the root has never taken anything back.
  docker run --rm -i --network none --user 1000 -v c5-step-ca-data:/home/step:ro --entrypoint openssl "$OPENSSL_IMAGE" \
    ca -gencrl -config /dev/stdin -crldays 365 -cert /home/step/certs/root_ca.crt \
    -keyfile /home/step/secrets/root_ca_key -passin file:/home/step/secrets/password 2>/dev/null \
    <<<$'[ca]\ndefault_ca=d\n[d]\ndatabase=/dev/null\ndefault_md=sha256' >"$OUT/root.crl.new"
  mv "$OUT/root.crl.new" "$OUT/root.crl"
}

show() { echo "$1: valid until $(openssl x509 -in "$OUT/$1.crt" -noout -enddate | cut -d= -f2)"; }

case "${1:-}" in
setup)
  # Switch the revocation list on, say how long certificates may live, and what goes into each one (leaf.tpl).
  in_ca sh -c 'jq --rawfile leaf /dev/stdin "
      .crl = {enabled: true, generateOnRevoke: true, cacheDuration: \"24h\", idpURL: \"https://localhost:9000/crl\"}
      | .authority.claims = {minTLSCertDuration: \"1m\", defaultTLSCertDuration: \"8h\", maxTLSCertDuration: \"24h\"}
      | .authority.provisioners[0].options.x509.template = \$leaf" config/ca.json >/tmp/ca.json &&
    cat /tmp/ca.json >config/ca.json' <infra/certs/leaf.tpl
  # A new container also starts with an empty log: the first one contains the password.
  docker compose -f infra/compose/compose.yaml up -d --force-recreate --wait step-ca
  in_ca cat certs/root_ca.crt >"$OUT/ca.crt"
  "$0" crl ;;
today) for name in $SERVERS waf agent; do issue "$name"; show "$name"; done; "$0" crl ;;
issue) issue "$2" "${3:-}"; show "$2" ;;
renew)
  # Showing the old certificate is enough: no password, so a program can do this by itself.
  curl -sSf --cacert "$OUT/ca.crt" --cert "$OUT/$2.crt" --key "$OUT/$2.key" -X POST "$CA/renew" |
    in_ca jq -r '.crt + .ca' >"$OUT/$2.crt.new"
  mv "$OUT/$2.crt.new" "$OUT/$2.crt"; show "$2" ;;
revoke)
  serial=$(in_ca step certificate inspect --format json /dev/stdin <"$OUT/$2.crt" | in_ca jq -r .serial_number)
  token=$(in_ca step ca token --revoke --provisioner admin --provisioner-password-file secrets/password \
    "$serial" 2>/dev/null)
  in_ca step ca revoke --token "$token" "$serial" ;;
crl)
  curl -sSf --cacert "$OUT/ca.crt" "$CA/crl?pem" >"$OUT/ca.crl.new"
  mv "$OUT/ca.crl.new" "$OUT/ca.crl"
  [ -f "$OUT/root.crl" ] || root_list
  cat "$OUT/ca.crl" "$OUT/root.crl" >"$OUT/chain.crl" # the WAF checks the whole chain, so it needs both
  openssl crl -in "$OUT/ca.crl" -noout -text | grep -E "Next Update|Serial Number|No Revoked" ;;
backup)
  in_ca tar -czf - certs config secrets >"$BACKUP"; echo "saved: $BACKUP" ;;
*) sed -n '2,9s/^# *//p' "$0"; exit 1 ;;
esac
