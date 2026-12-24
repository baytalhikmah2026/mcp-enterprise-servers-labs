"""Fetch one file through the front door again and again, and see how long the way takes.

Run from the project folder:  uv run python scripts/pool_demo.py
"""
import anyio

from larkspur.client.connection import connect, load_server
from larkspur.perf.stopwatch import measure_async
from larkspur.settings import Settings

FILE = "s3://deal-files/shared/merger-timetable.txt"


async def main() -> None:
    async with connect(load_server("larkspur-gateway-http"), Settings()) as client:
        times = await measure_async(lambda: client.read_resource(FILE, cache_mode="bypass"), runs=15)
    print(f"15 times through the front door: median {times.median * 1000:.0f} ms, P95 {times.p95 * 1000:.0f} ms")


anyio.run(main)
