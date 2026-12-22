"""larkspur-ip-library: the MCP server for the companies' research notes and patents, searched by meaning.

Run:  uv run larkspur-ip-library          (stdio)
      uv run larkspur-http ip-library   (on the network, port 8103)
"""
import logging
from contextlib import asynccontextmanager
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from larkspur import __version__
from larkspur.embeddings import Embedder
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller_side, token_rules
from larkspur.security.gate import Gate
from larkspur.security.labels import may_see
from larkspur.settings import Settings
from larkspur.stores.vectors import Hit, VectorStore

log = logging.getLogger(__name__)


def open_store(settings: Settings) -> VectorStore:
    """The library named in the settings. Only its own client library is loaded."""
    if settings.vector_store == "pinecone":
        from larkspur.stores.pinecone import PineconeStore

        return PineconeStore(settings)
    from larkspur.stores.milvus import MilvusStore

    return MilvusStore(settings)


def build_server(
    settings: Settings | None = None,
    verifier: TokenVerifier | None = None,
    store: VectorStore | None = None,
    embedder: Embedder | None = None,
) -> MCPServer:
    """Create the server. Tests bring their own store and embedder."""
    settings = settings or Settings()
    embedder = embedder or Embedder(settings)
    library = {"store": store}

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        library["store"] = store or open_store(settings)
        try:
            yield
        finally:
            await library["store"].close()

    mcp = MCPServer(
        "larkspur-ip-library",
        version=__version__,
        instructions="Research notes and patent summaries of Project Larkspur, searched by meaning. Synthetic data only.",
        lifespan=lifespan,
        middleware=[record_requests, Gate(settings, "ip-library")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "ip-library:read") if verifier else None,
    )

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def search_by_meaning(
        question: Annotated[str, Field(min_length=3, max_length=300, description="what you want to know, in plain words")],
        limit: Annotated[int, Field(ge=1, le=10, description="how many passages at most")] = 3,
    ) -> list[Hit]:
        """Find passages in the research library that are about the same thing as the question, even in other words."""
        side = caller_side(settings)
        try:
            hits = await library["store"].search(side, await embedder.question(question), 20)
        except Exception as error:  # the model, the network or the library: the caller can't tell them apart
            log.error("search_by_meaning: %s: %s", type(error).__name__, error)
            raise ToolError("the research library can't answer right now; try again in a moment") from None
        allowed = [hit for hit in hits if may_see(f"library://{hit.document}")]
        close = [hit for hit in allowed if hit.score >= settings.min_score][:limit]
        log.info("search_by_meaning: %d of %d passages are close enough", len(close), len(hits))
        return close

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
