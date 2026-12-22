"""Ask for the list of documents many times at once, with one token, and count the answers.

Run from the project folder:  uv run python scripts/burst.py [how many]
"""
import subprocess
import sys
import time
from collections import Counter

import anyio
import httpx2

from larkspur.security.tls import client_context
from larkspur.settings import Settings

VERSION = "2026-07-28"
MESSAGE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "list_documents",
        "arguments": {},
        "_meta": {
            "io.modelcontextprotocol/protocolVersion": VERSION,
            "io.modelcontextprotocol/clientInfo": {"name": "burst", "version": "1"},
            "io.modelcontextprotocol/clientCapabilities": {},
        },
    },
}
HEADERS = {
    "Accept": "application/json, text/event-stream",
    "MCP-Protocol-Version": VERSION,
    "Mcp-Method": "tools/call",
    "Mcp-Name": "list_documents",
}


async def main(how_many: int) -> None:
    settings = Settings()
    token = subprocess.check_output([sys.executable, "scripts/get_token.py"], text=True).strip()
    answers = []

    async with httpx2.AsyncClient(verify=client_context(settings)) as http:

        async def knock() -> None:
            headers = HEADERS | {"Authorization": f"Bearer {token}"}
            answers.append(await http.post(settings.public_url, headers=headers, json=MESSAGE))

        await knock()  # opens the connection
        started = time.perf_counter()
        async with anyio.create_task_group() as tasks:
            for _ in range(how_many - 1):
                tasks.start_soon(knock)
        seconds = time.perf_counter() - started

    print(f"{how_many} requests in {seconds:.1f} s")
    for status, count in sorted(Counter(answer.status_code for answer in answers).items()):
        print(f"  {status}: {count}")
    for answer in answers:
        if answer.status_code == 429:
            print({name: value for name, value in answer.headers.items() if "ratelimit" in name or name == "retry-after"})
            break


anyio.run(main, int(sys.argv[1]) if len(sys.argv) > 1 else 40)
