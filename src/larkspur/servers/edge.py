"""larkspur-edge: the MCP server that lives next to hall 2. It answers from its own diary, with or without a line.

Run:  see larkspur-edge in infra/mcp/mcp.json (it starts inside the container c5-site-edge)
"""
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.edge.diary import Diary, Summary
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings


class History(BaseModel):
    waiting: int = Field(description="summaries that the office hasn't confirmed yet; more than a few: the line is dead")
    summaries: list[Summary] = Field(description="the newest first")


def build_server(settings: Settings | None = None, verifier: TokenVerifier | None = None) -> MCPServer:
    settings = settings or Settings()
    diary = Diary(settings.edge_diary)
    mcp = MCPServer(
        "larkspur-edge",
        version=__version__,
        instructions="What the sensors of hall 2 have said, summed up. A simulation. Works without a line to the office.",
        middleware=[record_requests, Gate(settings, "edge")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "edge:read") if verifier else None,
    )

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def hall_history(
        hall: Annotated[Literal["hall-2"], Field(description="the hall; there's only this one so far")],
        count: Annotated[int, Field(ge=1, le=60, description="how many summaries")] = 5,
    ) -> History:
        """How warm it was lately: lowest, average and highest for each stretch of time, and what still waits for the office."""
        return History(waiting=len(diary.waiting()), summaries=diary.last(count))

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
