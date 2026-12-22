"""Subscribe to a plant, and print its state whenever there is news, until Ctrl+C.

Run from the project folder:
  uv run python scripts/watch_plant.py north        the standard way: MCP over stdio
  uv run python scripts/get_token.py plant-stream:read | uv run python scripts/watch_plant.py north --ws
                                                    over our own WebSocket bridge, with a token from the pipe
"""
import argparse
import sys
from contextlib import asynccontextmanager

import anyio
from mcp import Client

from larkspur.client.agent import connect, load_server
from larkspur.security.tls import client_context
from larkspur.settings import Settings
from larkspur.transport.websocket import websocket_client


@asynccontextmanager
async def open_client(ws: bool):
    settings = Settings()
    if not ws:
        async with connect(load_server("larkspur-plant-stream"), settings) as client:
            yield client
        return
    token = sys.stdin.readline().strip()
    async with Client(websocket_client("wss://localhost:8106/ws", client_context(settings), token)) as client:
        yield client


async def main(plant: str, ws: bool) -> None:
    uri, updates = f"plant://{plant}/latest", 0
    async with open_client(ws) as client, client.listen(resource_subscriptions=[uri]) as events:
        print(f"listening to {uri}", flush=True)
        async for _ in events:  # the news only says "it changed"; we fetch the state ourselves
            updates += 1
            state = (await client.read_resource(uri)).contents[0].text
            print(f"--- update {updates}\n{state}", flush=True)


parser = argparse.ArgumentParser(description="Watch one plant.")
parser.add_argument("plant", choices=["north", "south"])
parser.add_argument("--ws", action="store_true", help="use the WebSocket bridge")
args = parser.parse_args()
try:
    anyio.run(main, args.plant, args.ws)
except KeyboardInterrupt:
    print("stopped")
