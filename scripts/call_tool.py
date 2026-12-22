"""Call one tool of the secured data room, as the agent, and show what comes back.

Run from the project folder:  uv run python scripts/call_tool.py [--write] read_document document=quillon/finance/q3-summary
"""
import sys

import anyio
from mcp import MCPError

from larkspur.client.agent import connect, load_server, result_text
from larkspur.settings import Settings


async def main(tool: str, arguments: dict[str, str], may_write: bool) -> None:
    settings = Settings()
    if may_write:
        settings.agent_scopes = "dataroom:read dataroom:write"
    async with connect(load_server("larkspur-dataroom-http"), settings) as client:
        try:
            print(result_text(await client.call_tool(tool, arguments)))
        except MCPError as error:
            print(f"stopped on the way, before the tool ran: {error}")


words = [word for word in sys.argv[1:] if word != "--write"]
if not words:
    sys.exit(__doc__)
anyio.run(main, words[0], dict(pair.split("=", 1) for pair in words[1:]), "--write" in sys.argv)
