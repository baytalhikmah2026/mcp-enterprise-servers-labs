"""larkspur-plant-stream: the MCP server that knows what is happening at the plants right now.

Run:  uv run larkspur-plant-stream        (stdio)
      uv run larkspur-http plant-stream   (on the network, port 8106; also as a WebSocket, at /ws)
"""
import logging
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from mcp import MCPError
from mcp.server import CallNext, HandlerResult, MCPServer, ServerRequestContext
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from mcp.server.subscriptions import InMemorySubscriptionBus, ResourceUpdated
from mcp.types import INVALID_REQUEST, ToolAnnotations
from pydantic import Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller_side, token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.plant import PlantEvent, PlantFeed
from larkspur.stores.vectors import visible

log = logging.getLogger(__name__)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
Plant = Literal["north", "south"]


def summary(plant: str, events: list[PlantEvent], alarms: list[PlantEvent], seen: int) -> str:
    """The state of a plant in a few lines: small enough to put in front of a model again and again."""
    if not events:
        return f"plant {plant}: no news yet"
    lines = [f"plant {plant}: {seen} events so far", f"latest ({events[-1].time:%d %b %H:%M}): {events[-1].text}"]
    lines += [f"alarm ({event.time:%d %b %H:%M}): {event.text}" for event in alarms[-3:]]
    return "\n".join(lines)


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, feed: PlantFeed | None = None
) -> MCPServer:
    """Create the server. Tests bring a feed of their own."""
    settings = settings or Settings()
    feed = feed or PlantFeed(settings)
    news = InMemorySubscriptionBus()

    async def tell(plant: str) -> None:
        await news.publish(ResourceUpdated(uri=f"plant://{plant}/latest"))

    async def listeners_too(ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
        """A tap on the shoulder says that something has happened. So it needs the same right as the news itself."""
        if ctx.method == "subscriptions/listen" and "halvenwick" not in visible(caller_side(settings)):
            raise MCPError(INVALID_REQUEST, "there are no plants to see here")
        return await call_next(ctx)

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        async with feed.running(tell):
            yield

    mcp = MCPServer(
        "larkspur-plant-stream",
        version=__version__,
        instructions="Live events from Halvenwick's plants. Synthetic data only.",
        lifespan=lifespan,
        subscriptions=news,
        middleware=[record_requests, Gate(settings, "plant-stream"), listeners_too],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "plant-stream:read") if verifier else None,
    )

    async def check() -> None:
        """May this caller see the plants, and can we hear them? "No news" and "can't hear" must never look alike."""
        if "halvenwick" not in visible(caller_side(settings)):  # both plants are Halvenwick's
            raise ToolError("there are no plants to see here")
        if not await feed.caught_up():
            raise ToolError("we can't hear the plants right now; try again in a moment")

    @mcp.resource("plant://{plant}/latest", name="latest", title="A plant right now", mime_type="text/plain")
    async def latest(plant: Plant) -> str:
        """The latest event and the last alarms of one plant. Subscribe to it, and you hear when it changes."""
        try:
            await check()
        except ToolError as error:
            raise ResourceError(str(error)) from None
        return summary(plant, list(feed.events[plant]), list(feed.alarms[plant]), feed.seen[plant])

    @mcp.tool(annotations=READ_ONLY)
    async def plant_events(
        plant: Plant,
        kind: Annotated[Literal["info", "warning", "alarm"] | None, Field(description="leave out for all kinds")] = None,
        limit: Annotated[int, Field(ge=1, le=20)] = 5,
    ) -> list[PlantEvent]:
        """The latest events of one plant, oldest first."""
        await check()
        source = feed.alarms if kind == "alarm" else feed.events
        events = [event for event in source[plant] if kind in (None, event.kind)][-limit:]
        log.info("plant_events: %s: %d events", plant, len(events))
        return events

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
