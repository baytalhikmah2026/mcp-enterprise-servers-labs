#!/usr/bin/env bash
# Let ZAP look at our own data room from the outside, with the agent's certificate in its pocket.
# Run from the project folder, with the building open:  scripts/scan.sh         walk around and look
#                                                      scripts/scan.sh plan    send the letters in infra/zap/plan.yaml
set -euo pipefail

mkdir -p reports/zap
chmod 777 reports/zap  # ZAP runs as a user of its own and leaves its report here
password=$(openssl rand -hex 12)
# ZAP wants certificate and key together in one file. That format is called PKCS#12.
openssl pkcs12 -export -inkey infra/certs/out/agent.key -in infra/certs/out/agent.crt \
  -out reports/zap/agent.p12 -passout "pass:$password"
chmod 644 reports/zap/agent.p12
trap 'rm -f reports/zap/agent.p12' EXIT  # a key belongs in no report

# ZAP moves into the gate's network, so "localhost:8443" is the gate itself.
in_zap() {
  docker run --rm --name c5-zap --network container:c5-waf --memory 2g \
    -v "$PWD/reports/zap:/zap/wrk" -v "$PWD/infra/zap:/zap/plans:ro" zaproxy/zap-stable:2.17.1 "$@"
}
PASS=(-config network.clientCertificates.use=true
  -config network.clientCertificates.pkcs12.file=/zap/wrk/agent.p12
  -config "network.clientCertificates.pkcs12.password=$password")
if [ "${1:-}" = plan ]; then # it sends our own letters; 8080, its usual port, belongs to the gate
  in_zap zap.sh -cmd -silent -port 8099 "${PASS[@]}" -autorun /zap/plans/plan.yaml
else # it walks around and looks
  in_zap zap-baseline.py -t https://localhost:8443/mcp -m 1 -I -w scan.md -z "-silent ${PASS[*]}"
fi
