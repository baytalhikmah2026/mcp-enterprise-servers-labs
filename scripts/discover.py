"""Connect to the data room server as an MCP client and print what it offers.

Run from the project folder:  uv run python scripts/discover.py
"""
import anyio
from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "larkspur-dataroom"])


async def main() -> None:
    async with Client(SERVER) as client:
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
    anyio.run(main)
