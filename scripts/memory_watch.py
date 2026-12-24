"""Ask the data room the same question thousands of times inside one program, and watch its memory.

Run from the project folder:  uv run python scripts/memory_watch.py [--leaky] [--where] [--calls 3000]
"""
import argparse
import gc
import os
import subprocess
import sys
import tempfile
import tracemalloc
from pathlib import Path

import anyio
from mcp import Client

from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings

QUESTION = ("read_document", {"document": "halvenwick/contracts/supply-agreement"})


def megabytes() -> float:
    """What this program holds right now, as the operating system sees it (resident memory)."""
    return int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(os.getpid())])) / 1024


async def main(calls: int, leaky: bool, where: bool) -> None:
    with tempfile.TemporaryDirectory() as folder:  # thousands of practice calls don't belong in your real logbook
        server = build_server(Settings(audit_dir=Path(folder), calls_per_minute=10**9, purpose="valuation", log_level="ERROR"))
        if leaky:
            sys.path.insert(0, "examples")
            from leaky_statistics import remember_everything

            server.middleware.append(remember_everything)
        async with Client(server) as client:
            if (await client.call_tool(*QUESTION)).is_error:
                print("The data room says no. Is the judge awake? (c5-opa has to run)")
                return
            for _ in range(200):  # warming up: a program that has just started always grows
                await client.call_tool(*QUESTION)
            gc.collect()
            before = tracemalloc.take_snapshot() if where else None
            print(f"after the warm-up: {megabytes():6.1f} MB")
            for part in range(1, 4):
                for _ in range(calls // 3):
                    await client.call_tool(*QUESTION)
                gc.collect()
                print(f"after {part * (calls // 3):5} calls: {megabytes():6.1f} MB")
            if before:
                print("\nWhat has been added and never given back:")
                for one in tracemalloc.take_snapshot().compare_to(before, "lineno")[:5]:
                    spot = one.traceback[0]
                    print(f"{one.size_diff / 1024:8.0f} KB in {one.count_diff:6} pieces  {Path(spot.filename).name}:{spot.lineno}")


parser = argparse.ArgumentParser(description="Watch the data room's memory while it works.")
parser.add_argument("--calls", type=int, default=3000)
parser.add_argument("--leaky", action="store_true", help="with the practice leak from examples/")
parser.add_argument("--where", action="store_true", help="also show which lines of code hold the memory (slower)")
args = parser.parse_args()
if args.where:
    tracemalloc.start()
anyio.run(main, args.calls, args.leaky, args.where)
