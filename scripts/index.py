"""Index the data room twice: once waiting with progress, once with a ticket.

Run from the project folder:  uv run python scripts/index.py
"""
import time

import anyio
from mcp import Client, StdioServerParameters

SERVER = StdioServerParameters(command="uv", args=["run", "larkspur-dataroom"])


async def show_progress(progress: float, total: float | None, message: str | None) -> None:
    print(f"  {progress:.0f} of {total:.0f}  {message}")


async def main() -> None:
    async with Client(SERVER) as client:
        print("Waiting, with progress:")
        result = await client.call_tool("index_room", {}, progress_callback=show_progress)
        print(f"  {result.content[0].text}")

        print("With a ticket:")
        job = (await client.call_tool("start_indexing", {})).structured_content
        print(f"  ticket {job['job_id']}")
        while job["status"] == "working":
            asked = time.perf_counter()
            await client.call_tool("list_documents", {})
            waited = time.perf_counter() - asked
            job = (await client.call_tool("job_status", {"job_id": job["job_id"]})).structured_content
            print(f"  {job['status']}: {job['progress']:.0f} done; list_documents answered in {waited:.2f} s")
            await anyio.sleep(1)
        print(f"  {job['result']}")


if __name__ == "__main__":
    anyio.run(main)
