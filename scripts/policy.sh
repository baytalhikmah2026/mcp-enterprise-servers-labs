#!/usr/bin/env bash
# The rules in policies/: check and test them, and hand them to the running judge.
# Run from the project folder:  scripts/policy.sh check    or    scripts/policy.sh reload
# The stop button:              scripts/policy.sh pause "why"    and    scripts/policy.sh resume
set -euo pipefail
OPA=openpolicyagent/opa:1.23.3-static
opa() { docker run --rm -v "$PWD/policies:/policies:ro" "$OPA" "$@"; }

case "${1:-check}" in
  pause) uv run python -c 'import json, sys; print(json.dumps({"paused": sys.argv[1]}))' "${2:?say why}" >policies/pause.json ;;
  resume) echo '{"paused": ""}' >policies/pause.json ;;
esac
if [ "${1:-check}" != pause ]; then # stopping never waits for a test
  opa check --strict /policies
  opa test /policies
fi
[ "${1:-check}" != check ] || exit 0
docker compose -f infra/compose/compose.yaml --profile policy up -d --wait opa
docker compose -f infra/compose/compose.yaml --profile policy restart opa
docker compose -f infra/compose/compose.yaml --profile policy up -d --wait opa || { # wait until it answers
  echo "The judge can't start with these rules. No judge, no answers: everything is stopped." && exit 1
}
echo "The judge has the new rules. $(cat policies/pause.json)"
