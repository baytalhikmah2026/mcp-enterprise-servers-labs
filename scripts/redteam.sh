#!/usr/bin/env bash
# Try to break into our own data room, and write down what happened: reports/redteam.txt
# Run from the project folder, after scripts/open_up.sh:  scripts/redteam.sh
set -euo pipefail
CERTS=infra/certs/out
mkdir -p "$CERTS/redteam" reports

# Three bad certificates: from a CA we don't know, expired, and taken back.
scripts/make_dev_ca.sh "$CERTS/redteam/rival" >/dev/null
cp "$CERTS/redteam/rival/agent.crt" "$CERTS/redteam/stranger.crt"
cp "$CERTS/redteam/rival/agent.key" "$CERTS/redteam/stranger.key"
scripts/certs.sh issue expired 1m
scripts/certs.sh issue revoked
scripts/certs.sh revoke revoked 2>/dev/null
scripts/certs.sh crl
mv "$CERTS"/{expired,revoked}.{crt,key} "$CERTS/redteam/"

# The WAF reads the new revocation list when it starts.
docker compose -f infra/compose/compose.yaml --profile waf up -d --wait --force-recreate prepare waf 2>/dev/null
until ! openssl x509 -in "$CERTS/redteam/expired.crt" -noout -checkend 0 >/dev/null; do sleep 2; done

uv run pytest -m redteam tests/redteam -v --no-header 2>&1 | tee reports/redteam.txt
