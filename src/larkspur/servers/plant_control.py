"""larkspur-plant-control: the MCP server for the cooling of hall 2. One knob, small steps, and a person who agrees.

Run:  uv run larkspur-plant-control          (stdio)
      uv run larkspur-http plant-control     (on the network, port 8116)
"""
import logging
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult, RequestStateSecurity, Resolve
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller_id, need_scope, token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.hall import Climate, HallStore, NoAnswer, Refused

log = logging.getLogger(__name__)
STEP = Decimal("1.0")  # degrees at a time; the machines in the hall don't like sudden changes
Place = Annotated[Literal["hall-2"], Field(description="the hall; there's only this one so far")]
Degrees = Annotated[Decimal, Field(ge=18, le=24, decimal_places=1, description="degrees Celsius, for example 21.5")]


class Yes(BaseModel):
    approve: bool = Field(description="yes, change it")


@asynccontextmanager
async def controller() -> AsyncIterator[None]:
    """Turns the controller's troubles into sentences."""
    try:
        yield
    except NoAnswer:
        raise ToolError("the controller doesn't answer; is somebody working on it?") from None
    except Refused:
        raise ToolError("the controller has refused that; nothing was changed") from None


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: HallStore | None = None
) -> MCPServer:
    """Create the server. Tests bring a hall of their own."""
    settings = settings or Settings()
    store = store or HallStore(settings)
    key = settings.state_key.get_secret_value() or secrets.token_hex(32)
    mcp = MCPServer(
        "larkspur-plant-control",
        version=__version__,
        instructions="The cooling of hall 2 in plant North. A simulation. A person is asked before anything is changed.",
        middleware=[record_requests, Gate(settings, "plant-control")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "plant-control:read", "plant-control:write") if verifier else None,
        request_state_security=RequestStateSecurity(keys=[key], ttl=settings.answer_minutes * 60),
    )

    async def near_enough(hall: Place, degrees: Degrees) -> Climate:
        async with controller():
            now = await store.read()
        if abs(degrees - now.set_point) > STEP:
            raise ToolError(f"not changed: it's set to {now.set_point}, and one step is at most {STEP} degrees")
        return now

    async def ask_a_person(hall: Place, degrees: Degrees) -> Elicit[Yes]:
        need_scope("plant-control:write")
        now = await near_enough(hall, degrees)
        # No temperature in here! It moves all the time, and a question with new words is a new question: asked again.
        return Elicit(f"Set the cooling of {hall} from {now.set_point} to {degrees} degrees?", Yes)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def hall_climate(hall: Place) -> Climate:
        """How warm it is in the hall, what the cooling aims for, the pressure, and whether there's an alarm."""
        async with controller():
            return await store.read()

    @mcp.resource("plc://halls/{hall}", mime_type="application/json")
    async def hall_now(hall: str) -> str:
        """A hall as its controller sees it at this moment."""
        if hall != "hall-2":
            raise ResourceNotFoundError(f"no hall called {hall!r}; there's only hall-2 so far")
        async with controller():
            return (await store.read()).model_dump_json()

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=False))
    async def set_cooling(
        hall: Place, degrees: Degrees, answer: Annotated[ElicitationResult[Yes], Resolve(ask_a_person)]
    ) -> str:
        """Set what the cooling aims for: 18 to 24 degrees, at most 1 degree per step. A person is asked first."""
        need_scope("plant-control:write")
        if not isinstance(answer, AcceptedElicitation) or not answer.data.approve:
            raise ToolError(f"not changed: nobody said yes ({answer.action})")
        await near_enough(hall, degrees)  # once more: while the person was thinking, somebody may have turned the knob
        try:
            async with controller():
                await store.aim_for(degrees)
                now = await store.read()
        except ToolError as error:
            if isinstance(error.__context__, NoAnswer):
                raise ToolError("nobody knows whether that has worked; don't repeat it, look at hall_climate first") from None
            raise
        log.info("set_cooling: %s to %s by %s", hall, now.set_point, caller_id() or "local")
        if now.set_point != degrees:
            raise ToolError(f"it's set to {now.set_point} instead; somebody else is turning the knob, too")
        return f"{hall} now aims for {now.set_point} degrees; it's {now.temperature} at the moment"

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
