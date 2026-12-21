#!/usr/bin/env bash
# Look at an MCP server with the pinned MCP Inspector (CLI mode) and check its answers.
# Usage, from the project folder:  scripts/check_server.sh [server name in infra/mcp/mcp.json]
set -uo pipefail

SERVER="${1:-larkspur-dataroom}"
INSPECTOR=(npx --yes @modelcontextprotocol/inspector@2.20.0 --cli
           --config infra/mcp/mcp.json --server "$SERVER" --format json -q)
failures=0

report() {  # report <ok: 0 or 1> "<what was checked>"
  if [ "$1" -eq 1 ]; then echo "ok  $2"; else echo "!!  $2"; failures=$((failures + 1)); fi
}

# 1. The server answers, and in the 2026-07-28 protocol.
answer=$("${INSPECTOR[@]}" --method initialize 2>/dev/null)
[[ "$answer" == *'"protocolVersion":"2026-07-28"'* ]]; report $(( $? == 0 )) "answers in protocol 2026-07-28"

# 2. It lists its tools and resources (exit code 0 = success).
"${INSPECTOR[@]}" --method tools/list >/dev/null 2>&1; report $(( $? == 0 )) "lists its tools"
"${INSPECTOR[@]}" --method resources/list >/dev/null 2>&1; report $(( $? == 0 )) "lists its resources"

# 3. It refuses a tool that doesn't exist (exit code 5 = the server said no).
"${INSPECTOR[@]}" --method tools/call --tool-name no_such_tool >/dev/null 2>&1
report $(( $? == 5 )) "refuses an unknown tool"

if [ "$failures" -eq 0 ]; then echo "All checks passed for $SERVER."; else echo "$failures check(s) failed for $SERVER."; fi
exit "$failures"
