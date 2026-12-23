#!/usr/bin/env bash
# Fill the graph: open the lock, load the supply chain, lock again. Safe to run again.
set -euo pipefail
KEYS="$HOME/.config/larkspur/neo4j.env"
compose="docker compose -f infra/compose/compose.yaml --profile graph"
if [ ! -f "$KEYS" ]; then
  password=$(openssl rand -hex 16)
  (umask 077; echo "NEO4J_AUTH=neo4j/$password" >"$KEYS")
  echo "LARKSPUR_NEO4J_PASSWORD=$password" >>"$HOME/.config/larkspur/larkspur.env"
fi

lock() { $compose up -d --wait neo4j; } # the same container again, with the lock closed
trap lock EXIT                            # whatever goes wrong below, the lock closes again
GRAPH_READ_ONLY=false $compose up -d --wait neo4j
docker exec -i c5-neo4j sh -c 'cypher-shell -u neo4j -p "${NEO4J_AUTH#neo4j/}"' <infra/neo4j/supply-chain.cypher
trap - EXIT
lock
echo "The graph is loaded, and locked."
