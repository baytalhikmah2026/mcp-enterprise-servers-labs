"""Lines to other servers that stay open, and a limit on how many may use them at once."""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import anyio
import httpx2
from mcp.server.mcpserver.exceptions import ToolError

from larkspur.metrics import POOL_IN_USE, POOL_WAITING
from larkspur.security.tls import certificate, client_context
from larkspur.settings import Settings

log = logging.getLogger(__name__)


class OpenLines(httpx2.AsyncBaseTransport):
    """The way to one server. It carries envelopes and never looks inside, so everybody may share it."""

    def __init__(self, settings: Settings, name: str) -> None:
        self.settings, self.name = settings, name
        self.places = anyio.CapacityLimiter(settings.lake_places)
        self.lines: httpx2.AsyncBaseTransport | None = None
        self.old: httpx2.AsyncBaseTransport | None = None
        self.made_with = 0.0  # when the certificate was written that our lines were opened with
        POOL_IN_USE.labels(name).set_function(lambda: self.places.statistics().borrowed_tokens)
        POOL_WAITING.labels(name).set_function(lambda: self.places.statistics().tasks_waiting)

    def connect(self) -> httpx2.AsyncBaseTransport:
        return httpx2.AsyncHTTPTransport(
            verify=client_context(self.settings),
            limits=httpx2.Limits(
                max_connections=self.settings.lake_places,
                max_keepalive_connections=self.settings.lake_places,
                keepalive_expiry=30,  # seconds without work, then we hang up; the server would wait for 60
            ),
        )

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        written = certificate(self.settings, self.settings.client_cert)[0].stat().st_mtime
        if self.lines is None or written != self.made_with:  # the first call, or a new certificate since this morning
            # Somebody may still be talking on yesterday's lines. They stay until the next certificate comes.
            stale, self.old = self.old, self.lines
            self.lines, self.made_with = self.connect(), written  # first the new ones, then hang up: nobody comes in between
            if stale:
                await stale.aclose()
        return await self.lines.handle_async_request(request)

    async def aclose(self) -> None:
        """Every client calls this when it's finished. The lines stay open for the next one."""

    @asynccontextmanager
    async def place(self) -> AsyncIterator[None]:
        """One of the few places on the lines. Whoever waits too long gets a clear answer, and can come back."""
        me = object()
        try:
            with anyio.fail_after(self.settings.lake_wait_seconds):
                await self.places.acquire_on_behalf_of(me)
        except TimeoutError:
            log.warning("all %s places to %s are taken", self.settings.lake_places, self.name)
            raise ToolError(f"{self.name} is busy; try again in a few seconds") from None
        try:
            yield
        finally:
            self.places.release_on_behalf_of(me)
