"""Read documents at a steady pace, as one busy agent would, and count what comes back.

Run from the project folder:  uv run python scripts/load.py shared/brief/deal-brief [seconds] [calls per second]
"""
import argparse
import itertools
import time
from collections import Counter

import anyio
from mcp import MCPError

from larkspur.client.agent import connect, load_server, result_text
from larkspur.settings import Settings

SERVER = "io.modelcontextprotocol/serverInfo"  # every answer says who has given it


async def main(document: str, seconds: int, pace: float) -> None:
    settings, seen, versions = Settings(), Counter(), Counter()
    async with connect(load_server("larkspur-dataroom-http"), settings) as client:

        async def read() -> None:
            try:
                answer = await client.call_tool("read_document", {"document": document})
                seen["refused" if answer.is_error else "answered"] += 1
                seen["bytes"] += len(result_text(answer).encode())
                versions[(answer.meta or {}).get(SERVER, {}).get("version", "?")] += 1
            except (MCPError, OSError) as error:
                seen["failed"] += 1
                print(f"  failed: {type(error).__name__}: {error}")

        started = time.monotonic()
        async with anyio.create_task_group() as tasks:
            for number in itertools.count():
                if number and number % round(pace * 15) == 0:
                    passed = time.monotonic() - started
                    print(f"{passed:4.0f} s  {seen['answered']:4} answered, {seen['refused']} refused, "
                          f"{seen['failed']} failed, {seen['bytes'] / passed:6.0f} bytes per second, "
                          f"versions {dict(sorted(versions.items()))}")
                if time.monotonic() - started >= seconds:
                    break
                tasks.start_soon(read)
                await anyio.sleep(max(0, started + (number + 1) / pace - time.monotonic()))


parser = argparse.ArgumentParser(description="Read documents at a steady pace.")
parser.add_argument("document")
parser.add_argument("seconds", nargs="?", type=int, default=120)
parser.add_argument("pace", nargs="?", type=float, default=1.8, help="calls per second; more than 2 is too many for one caller")
args = parser.parse_args()
anyio.run(main, args.document, args.seconds, args.pace)
