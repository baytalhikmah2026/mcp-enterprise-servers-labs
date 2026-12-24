"""Check a secured server from the outside: it serves us, and nobody else. Without a name, it's the data room's turn.

Run from the project folder, with the server running:  uv run python scripts/check_secure.py [larkspur-finance-http]
"""
import ssl
import sys

import anyio
import httpx2

from larkspur.client.agent import connect, load_server
from larkspur.security.tls import client_context
from larkspur.settings import Settings

SERVER = sys.argv[1] if len(sys.argv) > 1 else "larkspur-dataroom-http"
failures = 0


def report(ok: bool, what: str) -> None:
    global failures
    failures += not ok
    print("ok " if ok else "!! ", what)


async def turned_away(address: str, **options) -> bool:
    """True if this address hangs up on us, or says 400 without letting us in (that's how a WAF does it)."""
    try:
        async with httpx2.AsyncClient(**options) as http:
            return (await http.get(address)).status_code == 400
    except httpx2.TransportError:
        return True


async def main() -> None:
    settings = Settings()
    address = load_server(SERVER)

    async with connect(address, settings) as client:
        report(client.protocol_version == "2026-07-28", "answers us in protocol 2026-07-28")
        report(len((await client.list_tools()).tools) > 0, "lists its tools")
        report((await client.call_tool("no_such_tool", {})).is_error, "refuses an unknown tool")

    async with httpx2.AsyncClient(verify=client_context(settings)) as http:
        report((await http.post(address)).status_code == 401, "asks a caller without a token for one")
    our_ca_only = ssl.create_default_context(cafile=settings.certs_dir / "ca.crt")
    report(await turned_away(address, verify=our_ca_only), "turns away a caller without a certificate")
    if (stranger := settings.certs_dir / "redteam/stranger.crt").exists():  # from a CA that we don't know (Lab 30)
        theirs = ssl.create_default_context(cafile=settings.certs_dir / "ca.crt")
        theirs.load_cert_chain(stranger, stranger.with_suffix(".key"))
        report(await turned_away(address, verify=theirs), "turns away a stranger's certificate")
    report(await turned_away(address.replace("https://", "http://")), "does not speak plain HTTP")


anyio.run(main)
print("All checks passed." if not failures else f"{failures} check(s) failed.")
sys.exit(failures)
