#!/usr/bin/env bash
# The rules in policies/: check and test them, and hand them to the running judge.
# Run from the project folder:  scripts/policy.sh check    or    scripts/policy.sh reload
set -euo pipefail
OPA=openpolicyagent/opa:1.23.3-static
opa() { docker run --rm -v "$PWD/policies:/policies:ro" "$OPA" "$@"; }

opa check --strict /policies
opa test /policies
[ "${1:-check}" = reload ] || exit 0
docker compose -f infra/compose/compose.yaml --profile policy up -d --wait opa
docker compose -f infra/compose/compose.yaml --profile policy restart opa
docker compose -f infra/compose/compose.yaml --profile policy up -d --wait opa # wait until it answers
echo "The judge has the new rules."
