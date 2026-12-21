"""larkspur-dataroom: the MCP server that opens the Project Larkspur data room to AI analysts.

It speaks MCP over stdio: one JSON message per line on standard input and output.
Never print() here: standard output belongs to the protocol. Logs go to standard error.

Run:  uv run larkspur-dataroom
"""
import logging

from mcp.server import MCPServer

from larkspur import __version__
from larkspur.settings import Settings

log = logging.getLogger(__name__)


def build_server(settings: Settings | None = None) -> MCPServer:
    """Create the server and register everything it offers."""
    settings = settings or Settings()
    room = settings.dataroom_dir.resolve()

    mcp = MCPServer(
        "larkspur-dataroom",
        version=__version__,
        instructions="Orrinmoor Advisory's data room for Project Larkspur. Synthetic data only.",
    )

    @mcp.resource("dataroom://shared/brief/deal-brief", mime_type="text/markdown", title="Deal brief")
    def deal_brief() -> str:
        """The Project Larkspur brief for analysts: the deal, the timeline, the contacts."""
        return (room / "shared" / "brief" / "deal-brief.md").read_text(encoding="utf-8")

    @mcp.tool()
    def list_documents() -> list[str]:
        """List every document in the data room as company/section/document."""
        documents = sorted(p.relative_to(room).with_suffix("").as_posix() for p in room.rglob("*.md"))
        log.info("list_documents: %d documents", len(documents))
        return documents

    return mcp


mcp = build_server()


def main() -> None:
    mcp.run()  # stdio
