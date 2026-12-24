"""Open lines that everybody shares, and tokens that nobody shares."""
import os
import time

import anyio
import httpx2
import pytest
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

from larkspur.lake import Lake
from larkspur.pool import OpenLines
from larkspur.security import exchange

pytestmark = pytest.mark.anyio


def person(name: str, token: str = "", seconds: int = 300) -> AccessToken:
    return AccessToken(token=token or f"token of {name}", client_id="agent", scopes=[], expires_at=int(time.time()) + seconds, subject=name)


@pytest.fixture
def swaps(monkeypatch) -> list[str]:
    """Keycloak on paper: writes down who asked."""
    asked = []

    async def swap(settings, token, scope):
        asked.append(token)
        return {"access_token": f"{scope}, {token}", "expires_in": 300}

    monkeypatch.setattr(exchange, "swap", swap)
    return asked


@pytest.fixture
async def lake(settings, monkeypatch, swaps):
    """A real lake. Behind it stands one tiny server, which reads the name on every envelope out loud."""
    settings.lake_places, settings.lake_wait_seconds = 2, 0.1
    server = MCPServer("echo", log_level=None)

    @server.tool()
    async def who_am_i(ctx: Context) -> str:
        await anyio.sleep(0.05)
        return ctx.request_context.request.headers["authorization"]

    app = server.streamable_http_app(host="localhost")
    monkeypatch.setattr(Lake, "slip", lambda self: {})
    monkeypatch.setattr(OpenLines, "connect", lambda self: httpx2.ASGITransport(app))
    settings.lake_url, settings.certs_dir = "http://localhost:8102/mcp", settings.notes_dir
    settings.notes_dir.mkdir()
    for end in ("crt", "key"):
        (settings.certs_dir / f"{settings.client_cert}.{end}").touch()
    async with server.session_manager.run():
        yield Lake(settings)


async def ask(lake: Lake, who: AccessToken) -> str:
    auth_context_var.set(AuthenticatedUser(who))
    return await lake.ask("finance", "who_am_i", {})


async def test_two_people_at_the_same_moment(lake):
    heard = {}

    async def one(name: str) -> None:
        heard[name] = await ask(lake, person(name))

    async with anyio.create_task_group() as tasks:
        tasks.start_soon(one, "maren")
        tasks.start_soon(one, "tomas")
    assert heard == {name: f"Bearer finance:read, token of {name}" for name in ("maren", "tomas")}
    assert len(lake.lines) == 1  # and yet they used the same lines


async def test_the_third_one_waits_and_then_hears_a_clear_no(lake):
    async def hold() -> None:
        async with lake.lines_to("finance").place():
            await anyio.sleep_forever()

    async with anyio.create_task_group() as tasks:
        tasks.start_soon(hold)
        tasks.start_soon(hold)
        await anyio.sleep(0.01)  # both have a place now
        with pytest.raises(ToolError, match="finance is busy; try again"):
            await ask(lake, person("maren"))
        tasks.cancel_scope.cancel()
    assert "maren" in await ask(lake, person("maren"))  # the places are free again


async def test_a_key_is_used_again_but_never_by_somebody_else(settings, swaps):
    ring = exchange.KeyRing(settings)
    for who in (person("maren"), person("maren"), person("tomas"), person("maren", token="after a new sign-in")):
        assert who.token in await ring.swap(who, "finance:read")
    assert swaps == ["token of maren", "token of tomas", "after a new sign-in"]
    await ring.swap(person("maren"), "blobs:read")  # another door, another key
    assert len(swaps) == 4


async def test_a_key_ends_with_the_token_it_was_made_from(settings, swaps):
    ring = exchange.KeyRing(settings)
    for _ in range(2):
        await ring.swap(person("maren", seconds=10), "finance:read")
    assert len(swaps) == 2


async def test_a_new_certificate_means_new_lines(lake):
    lines = lake.lines_to("finance")
    await ask(lake, person("maren"))
    before = lines.lines
    await ask(lake, person("maren"))
    assert lines.lines is before
    os.utime(lake.settings.certs_dir / f"{lake.settings.client_cert}.crt", (1, 1))
    await ask(lake, person("maren"))
    assert lines.lines is not before and lines.old is before
