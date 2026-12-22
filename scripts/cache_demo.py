"""Ask the finance server the same question 20 times, and see who had to walk down to the database.

Run from the project folder:  LARKSPUR_SIDE=advisor uv run python scripts/cache_demo.py
"""
import statistics
import time

import anyio
from mcp import Client

from larkspur.metrics import CACHE_REQUESTS
from larkspur.servers.finance import build_server
from larkspur.settings import Settings


def count(result: str) -> int:
    return int(CACHE_REQUESTS.labels("finance", result)._value.get())


async def main() -> None:
    async with Client(build_server(Settings())) as client:  # the server runs inside this program, so we can read its counters
        times = []
        for _ in range(20):
            start = time.perf_counter()
            await client.call_tool("quarterly_figures", {"company": "halvenwick", "item": "cash"})
            times.append((time.perf_counter() - start) * 1000)
        print(f"first answer: {times[0]:.0f} ms, the others: about {statistics.median(times[1:]):.0f} ms")
        print(f"from the shelf: {count('hit')}, from the database: {count('miss')}")

        listed = await client.list_tools()
        print(f"hint for the list of tools: good for {listed.ttl_ms / 1000:.0f} seconds, {listed.cache_scope}")


anyio.run(main)
