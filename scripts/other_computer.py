"""Play the thief: a good token, used on a computer that shows another certificate.

Run from the project folder, after  scripts/certs.sh issue guest 1h
  uv run python scripts/other_computer.py            show our own certificate, "guest"
  uv run python scripts/other_computer.py --forge    and claim in the headers that it is the agent's
"""
import sys

import anyio
import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from larkspur.client.agent import load_server, result_text, sign_in
from larkspur.security.tls import client_context
from larkspur.settings import Settings

FORGED = {"X-SSL-Client-Verify": "SUCCESS", "X-SSL-Client-DN": "CN=agent"}


async def main(headers: dict[str, str]) -> None:
    address = load_server("larkspur-dataroom-http")
    settings = Settings(client_cert="guest")
    tls = client_context(settings)
    async with (
        httpx2.AsyncClient(verify=tls, auth=sign_in(address, settings, tls), headers=headers) as http,
        Client(streamable_http_client(address, http_client=http)) as client,
    ):
        print(result_text(await client.call_tool("who_am_i", {})))
        print(result_text(await client.call_tool("list_documents", {})))


anyio.run(main, FORGED if "--forge" in sys.argv else {})
