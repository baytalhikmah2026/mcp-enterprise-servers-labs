"""Make a few tool calls inside this program, then print what the metrics counted.

Run from the project folder:  uv run python scripts/metrics_demo.py
"""
import anyio
from mcp import Client
from prometheus_client import generate_latest

from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings


async def main() -> None:
    async with Client(build_server(Settings(watch_seconds=0))) as client:  # no second process: same program
        for _ in range(3):
            await client.call_tool("list_documents", {})
        await client.call_tool("read_document", {"document": "quillon/finance/q3-summary"})
        await client.call_tool("read_document", {"document": "quillon/finance/q4-summary"})
        await client.call_tool("open_the_safe", {})
    for line in generate_latest().decode().splitlines():
        if line.startswith("larkspur_") and "_created" not in line and "_bucket" not in line:
            print(line)


if __name__ == "__main__":
    anyio.run(main)
