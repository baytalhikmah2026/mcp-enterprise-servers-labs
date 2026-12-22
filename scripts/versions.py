"""Show how one server serves old and new clients at the same time.

Run from the project folder:  uv run python scripts/versions.py
"""
import anyio
from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "larkspur-dataroom"])
DOCUMENT = "quillon/finance/q3-summary"


async def visit(who: str, mode: str) -> None:
    """Connect the way this client would, and read the same document's shape."""
    async with Client(SERVER, mode=mode) as client:
        print(f"{who}: protocol {client.protocol_version}, server {client.server_info.version}")
        for tool in (await client.list_tools()).tools:
            label = (tool.meta or {}).get("com.orrinmoor/deprecated")
            if label:
                print(f"  {tool.name} goes away in {label['removal']}; use {label['replacement']}")
        old = await client.call_tool("document_stats", {"report": "word_count", "document": DOCUMENT})
        new = await client.call_tool("document_stats_v2", {"document": DOCUMENT})
        print(f"  document_stats     {old.content[0].text}")
        print(f"  document_stats_v2  {new.structured_content}")


async def main() -> None:
    await visit("new client", "auto")
    await visit("old client", "legacy")


if __name__ == "__main__":
    anyio.run(main)
