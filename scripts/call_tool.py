"""Call one tool of a server, as the agent, and show what comes back.

Run from the project folder:
  uv run python scripts/call_tool.py [--write] read_document document=quillon/finance/q3-summary
  uv run python scripts/call_tool.py --server larkspur-finance batch_report batch=HV-0398
  uv run python scripts/call_tool.py --purpose recall-check read_document document=halvenwick/contracts/supply-agreement
"""
import argparse

import anyio
from mcp import MCPError

from larkspur.client.agent import connect, load_server, result_text
from larkspur.security.context import PURPOSE
from larkspur.settings import Settings


async def main(server: str, tool: str, arguments: dict[str, str], may_write: bool, login: bool, purpose: str) -> None:
    settings = Settings(login=login)
    if may_write:
        settings.agent_scopes = "dataroom:read dataroom:write"
    async with connect(load_server(server), settings) as client:
        try:
            print(result_text(await client.call_tool(tool, arguments, meta={PURPOSE: purpose or settings.purpose})))
        except MCPError as error:
            print(f"stopped on the way, before the tool ran: {error}")


parser = argparse.ArgumentParser(description="Call one tool of a server from infra/mcp/mcp.json.")
parser.add_argument("tool")
parser.add_argument("arguments", nargs="*", metavar="NAME=VALUE")
parser.add_argument("--server", default="larkspur-dataroom-http")
parser.add_argument("--write", action="store_true", help="ask for the right to write, too")
parser.add_argument("--login", action="store_true", help="sign in as yourself, in the browser")
parser.add_argument("--purpose", default="", help="what you need it for, for example recall-check")
args = parser.parse_args()
pairs = dict(pair.split("=", 1) for pair in args.arguments)
anyio.run(main, args.server, args.tool, pairs, args.write, args.login, args.purpose)
