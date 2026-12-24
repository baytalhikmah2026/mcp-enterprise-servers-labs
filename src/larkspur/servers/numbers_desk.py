"""larkspur-numbers-desk: a colleague who is good with figures. To the lead it's one tool; inside, it's an agent.

It only knows the finance server. Documents, files and the sending of letters are out of its reach.

Run:  uv run larkspur-numbers-desk           (stdio)
      uv run larkspur-http numbers-desk      (network, port 8109)
"""
import logging
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.client.agent import run_agent
from larkspur.client.connection import connect, load_server
from larkspur.lake import Lake
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller, token_rules
from larkspur.security.context import CURRENT
from larkspur.security.gate import Gate
from larkspur.settings import Settings

log = logging.getLogger(__name__)
SYSTEM = (
    "You look up figures in a finance database. Batches have names like HV-0398. The two companies are quillon and "
    "halvenwick. Use the tools; never guess a number. Answer in one or two sentences, with the figures. "
    "If the tools don't know it, say so.{catalog}"
)


class DeskAnswer(BaseModel):
    """What the desk found out. The answer was written by a model; the steps show what it looked up."""

    answer: str
    steps: list[str] = Field(description="every call that the desk made on its way")


def build_server(settings: Settings | None = None, verifier: TokenVerifier | None = None, finance=None, llm=None) -> MCPServer:
    """Create the desk. Tests bring a finance server and a model of their own."""
    settings = settings or Settings()
    ours = settings.model_copy(update={
        "agent_tools": "finance__batch_report,finance__customer_deliveries,finance__quarterly_figures",
        "agent_max_steps": 4,
    })
    lake = Lake(settings)
    mcp = MCPServer(
        "larkspur-numbers-desk",
        version=__version__,
        instructions="Ask it about figures, batches and deliveries. One question at a time.",
        middleware=[record_requests, Gate(settings, "numbers-desk")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "numbers-desk:read") if verifier else None,
    )

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def ask_numbers_desk(
        question: Annotated[str, Field(min_length=5, max_length=500, description="one complete question")],
    ) -> DeskAnswer:
        """Ask a specialist about quarterly figures, batches of parts and deliveries to customers."""
        who, steps = CURRENT.get(), []
        # On the network, the desk swaps the caller's token for one that only opens finance. On stdio, the caller is you.
        door = connect(finance or load_server("larkspur-finance")) if caller() is None else lake.open("finance")
        try:
            async with door as opened:
                answer = await run_agent(
                    question, ours.model_copy(update={"purpose": who.purpose}), {"finance": opened}, llm=llm,
                    system=SYSTEM, run_id=who.run_id, say=lambda line: steps.append(line.strip()),
                )
        except ToolError:
            raise
        except Exception as error:  # the model or the finance server is away
            log.error("numbers desk: %s: %s", type(error).__name__, error)
            raise ToolError("the numbers desk can't work right now; go on without it") from None
        log.info("numbers desk: answered after %d steps", len(steps))
        return DeskAnswer(answer=answer, steps=steps)

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
