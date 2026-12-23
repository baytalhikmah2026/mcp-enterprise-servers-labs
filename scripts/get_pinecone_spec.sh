#!/usr/bin/env bash
# Fetch the public description of Pinecone's data API, for the practice server (Lab 34). It lands in var/, not in Git.
set -euo pipefail
COMMIT=bdb3db83b467ecf77d0236df192cd7cb11c235c6 # 10 December 2026
FILE=2026-07/db_data_2026-07.oas.yaml
mkdir -p "var/pinecone/$(dirname "$FILE")"
curl -fsSL "https://raw.githubusercontent.com/pinecone-io/pinecone-api/$COMMIT/$FILE" -o "var/pinecone/$FILE"
echo "$(grep -c 'operationId:' "var/pinecone/$FILE") operations in var/pinecone/$FILE"
