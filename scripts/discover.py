"""Connect to an MCP server from infra/mcp/mcp.json and print what it offers.

Run from the project folder:  uv run python scripts/discover.py [server name]
"""
import sys

import anyio

from larkspur.client.agent import connect, load_server


async def main(name: str = "larkspur-dataroom") -> None:
    async with connect(load_server(name)) as client:
        info = client.server_info
        print(f"server    {info.name} {info.version}")
        print(f"protocol  {client.protocol_version}")
        print(f"offers    {', '.join(sorted(client.server_capabilities.model_dump(exclude_none=True)))}")
        print(f"note      {client.instructions}")
        for tool in (await client.list_tools()).tools:
            print(f"tool      {tool.name}: {tool.description}")
        for resource in (await client.list_resources()).resources:
            print(f"resource  {resource.uri} ({resource.mime_type})")


if __name__ == "__main__":
    anyio.run(main, *sys.argv[1:2])
