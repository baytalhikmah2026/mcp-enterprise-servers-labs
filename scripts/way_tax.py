"""The same tool on three ways: inside one program, over stdio, and over the network. What does the way cost?

Run from the project folder:  uv run python scripts/way_tax.py
"""
import anyio
from mcp import Client

from larkspur.client.connection import connect, load_server
from larkspur.perf.stopwatch import measure_async, this_computer
from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings

RUNS = 100


async def main() -> None:
    settings = Settings()
    ways = {
        "inside one program": Client(build_server(settings)),
        "stdio": connect(load_server("larkspur-dataroom"), settings),
        "network, through every guard": connect(load_server("larkspur-dataroom-http"), settings),
    }
    print(f"{this_computer()}\n{RUNS} calls of list_documents, one after the other, in milliseconds.\n")
    print(f"{'':32}{'median':>8}{'P95':>8}{'P99':>8}")
    for name, way in ways.items():
        async with way as client:
            first = await client.call_tool("list_documents", {})  # it opens doors, so it doesn't count
            if first.is_error:
                print(f"{name:32}the answer was no, so there's nothing to measure: {first.content[0].text}")
                continue

            async def one_call() -> None:
                if (await client.call_tool("list_documents", {})).is_error:
                    raise RuntimeError("a guard has said no in the middle; wait a minute and start again")

            times = await measure_async(one_call, runs=RUNS, pause=0.6)  # slow enough for the limit of 120 calls a minute
        print(f"{name:32}{times.median * 1000:8.1f}{times.p95 * 1000:8.1f}{times.p99 * 1000:8.1f}")


anyio.run(main)
