"""larkspur-research: public papers and Quillon's own tests. What comes in is marked, and what goes out is checked.

Run:  uv run larkspur-research          (stdio)
"""
import csv
import logging
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import token_rules
from larkspur.security.gate import Gate
from larkspur.security.guards import fence
from larkspur.security.outgoing import Outgoing, Way
from larkspur.settings import Settings
from larkspur.stores.papers import NoPapers, PaperStore

log = logging.getLogger(__name__)
BENCH = Path("research/bench-tests.csv")
Words = Annotated[
    str, Field(pattern=r"^[A-Za-z0-9 -]{3,80}$", description="ordinary words, for example: infusion pump accuracy")
]


class Yes(BaseModel):
    approve: bool = Field(description="yes, these words may leave the house")


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: PaperStore | None = None
) -> MCPServer:
    """Create the server. Tests bring an arXiv of their own."""
    settings = settings or Settings()
    store, outgoing = store or PaperStore(settings), Outgoing()
    mcp = MCPServer(
        "larkspur-research",
        version=__version__,
        instructions="Public papers (outside text!) and Quillon's own bench tests (secret). Never mix the two in a search.",
        middleware=[record_requests, Gate(settings, "research")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "research:read") if verifier else None,
    )

    async def may_it_leave(words: Words) -> Elicit[Yes] | Yes:
        way = outgoing.check(words)
        if way is Way.STOP:
            raise ToolError("not sent: there's a word in it that never leaves this house; use ordinary words")
        if way is Way.GO:
            return Yes(approve=True)
        return Elicit(f"Send this search to arXiv, where strangers can read it: {words!r}?", Yes)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True))
    async def find_papers(words: Words, answer: Annotated[ElicitationResult[Yes], Resolve(may_it_leave)]) -> str:
        """Search arXiv for public papers. The words leave the house, so use ordinary ones, and no names or numbers of ours."""
        if not isinstance(answer, AcceptedElicitation) or not answer.data.approve:
            raise ToolError(f"not sent: nobody said yes ({answer.action})")
        try:
            papers = await store.find(words.split())
        except NoPapers as error:
            log.warning("arxiv: %s", error)
            raise ToolError("arXiv has nothing for us right now; try again later") from None
        where = "arXiv" if settings.research_live else "a saved example answer of arXiv (24 December 2026)"
        lines = "\n".join(f"{p.published}  {p.title} ({p.authors[0]} and others)  {p.address}" for p in papers if p.authors)
        return f"PUBLIC, from {where}: {len(papers)} papers\n{fence(lines, 'arXiv')}"

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def bench_tests(
        company: Annotated[Literal["quillon"], Field(description="whose tests; only Quillon has some here")],
    ) -> str:
        """Quillon's own tests of pumps on the bench. Secret: nothing from here may go into a search."""
        with BENCH.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        lines = [f"{r['date']}  {r['test']}, {r['pump']}: {r['flow_error_percent']} % error in {r['runs']} runs" for r in rows]
        return "\n".join([f"QUILLON, internal: {len(rows)} tests", *lines])

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
