"""larkspur-dataroom: the MCP server that opens the Project Larkspur data room to AI analysts.

It speaks MCP over stdio: one JSON message per line on standard input and output.
Never print() here: standard output belongs to the protocol. Logs go to standard error.

Run:  uv run larkspur-dataroom
"""
import logging
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.resources import FileResource

from larkspur import __version__
from larkspur.security.paths import OutsideDataRoom, safe_path
from larkspur.settings import Settings

log = logging.getLogger(__name__)


def document_id(room: Path, path: Path) -> str:
    """company/section/document, the same shape as the resource address."""
    return path.relative_to(room).with_suffix("").as_posix()


def first_heading(path: Path) -> str:
    """The document's first line without the leading '# ', used as its title."""
    first = path.read_text(encoding="utf-8").splitlines()[0]
    return first.removeprefix("# ").strip()


def build_server(settings: Settings | None = None) -> MCPServer:
    """Create the server and register everything it offers."""
    settings = settings or Settings()
    room = settings.dataroom_dir.resolve()

    mcp = MCPServer(
        "larkspur-dataroom",
        version=__version__,
        instructions="Orrinmoor Advisory's data room for Project Larkspur. Synthetic data only.",
    )

    # Every Markdown document becomes a resource: dataroom://<company>/<section>/<document>
    served: list[str] = []  # only the documents that passed the check: the allow-list
    for found in sorted(room.rglob("*.md")):
        doc = document_id(room, found)
        try:
            path = safe_path(room, found.relative_to(room))
        except OutsideDataRoom as error:
            log.warning("skipped %s: %s", doc, error)
            continue
        mcp.add_resource(
            FileResource(
                uri=f"dataroom://{doc}",
                name=doc,
                title=first_heading(path),
                mime_type="text/markdown",
                path=path,
            )
        )
        served.append(doc)
    log.info("data room ready: %d documents", len(served))

    @mcp.tool()
    def list_documents() -> list[str]:
        """List every document in the data room as company/section/document."""
        documents = sorted(served)
        log.info("list_documents: %d documents", len(documents))
        return documents

    return mcp


mcp = build_server()


def main() -> None:
    mcp.run()  # stdio
