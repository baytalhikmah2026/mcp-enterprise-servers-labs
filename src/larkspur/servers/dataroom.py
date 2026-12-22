"""larkspur-dataroom: the MCP server that opens the Project Larkspur data room to AI analysts.

It speaks MCP over stdio: one JSON message per line on standard input and output.
Never print() here: standard output belongs to the protocol. Logs go to standard error.

Run:  uv run larkspur-dataroom
"""
import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.resources import FileResource
from mcp.types import ToolAnnotations
from pydantic import Field

from larkspur import __version__
from larkspur.jobs import JobRegistry, JobStatus, index_documents
from larkspur.schemas import Company, DocumentName, KeyFigures
from larkspur.security.paths import OutsideDataRoom, safe_path
from larkspur.servers.catalogue import register_catalogue
from larkspur.servers.figures import read_figures
from larkspur.servers.prompts import register_prompts
from larkspur.settings import Settings

log = logging.getLogger(__name__)


def document_id(room: Path, path: Path) -> str:
    """company/section/document, the same shape as the resource address."""
    return path.relative_to(room).with_suffix("").as_posix()


def first_heading(path: Path) -> str:
    """The document's first line without the leading '# ', used as its title."""
    first = path.read_text(encoding="utf-8").splitlines()[0]
    return first.removeprefix("# ").strip()


# document_stats may only run these functions: an allow-list, never a shell command.
REPORTS = {
    "word_count": lambda text: f"{len(text.split())} words",
    "list_sections": lambda text: "\n".join(re.findall(r"^#{1,3} (.+)$", text, re.MULTILINE)),
}
NOTE_NAME = r"^[a-z0-9][a-z0-9-]{0,40}$"


def build_server(settings: Settings | None = None) -> MCPServer:
    """Create the server and register everything it offers."""
    settings = settings or Settings()
    room = settings.dataroom_dir.resolve()
    jobs = JobRegistry(settings.job_ttl_seconds)

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        """From the moment the server starts until it stops, jobs can run in the background."""
        async with jobs.running():
            yield

    mcp = MCPServer(
        "larkspur-dataroom",
        version=__version__,
        instructions="Orrinmoor Advisory's data room for Project Larkspur. Synthetic data only.",
        lifespan=lifespan,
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

    def open_document(document: str) -> str:
        """The text of one document, given as company/section/document."""
        try:
            path = safe_path(room, f"{document}.md")
        except OutsideDataRoom as error:
            log.warning("blocked: %s", error)
            raise ToolError(str(error)) from None
        if not path.is_file():
            raise ToolError(f"no document called {document!r}; use list_documents to see them all")
        return path.read_text(encoding="utf-8")

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def list_documents() -> list[str]:
        """List every document in the data room as company/section/document."""
        documents = sorted(served)
        log.info("list_documents: %d documents", len(documents))
        return documents

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def read_document(document: DocumentName) -> str:
        """Read the full text of one data-room document: its figures, tables and notes.

        Use this to answer any question about what a document says.
        """
        text = open_document(document)
        if len(text) > settings.max_doc_chars:
            text = text[: settings.max_doc_chars] + f"\n[truncated: {settings.max_doc_chars} of {len(text)} characters]"
        log.info("read_document: %s", document)
        return text

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False))
    def write_note(
        name: Annotated[str, Field(pattern=NOTE_NAME, description="lower-case letters, digits and dashes")],
        text: Annotated[str, Field(max_length=4000)],
    ) -> str:
        """Save an analyst's note as a new file. Existing notes are never overwritten."""
        notes = settings.notes_dir.resolve()
        notes.mkdir(parents=True, exist_ok=True)
        path = safe_path(notes, f"{name}.md")
        if path.exists():
            raise ToolError(f"a note called {name!r} already exists; choose another name")
        path.write_text(text, encoding="utf-8")
        log.info("write_note: %s (%d characters)", name, len(text))
        return f"saved note {name!r}"

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def document_stats(report: Literal["word_count", "list_sections"], document: DocumentName) -> str:
        """Describe a document's shape, never its content: its length or its headings.

        word_count counts words; list_sections lists the headings. To learn what a document says, use read_document.
        """
        log.info("document_stats: %s on %s", report, document)
        return REPORTS[report](open_document(document))

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def key_figures(company: Company) -> KeyFigures:
        """One company's Q3 money figures (revenue, research spending, profit, cash) with the change since Q2.

        Use this to compare the companies or to say how a figure changed. The percentages are already worked out.
        """
        source = f"{company}/finance/q3-summary"
        try:
            result = read_figures(company, source, open_document(source))
        except ValueError as error:
            log.warning("key_figures: %s: %s", source, error)
            raise ToolError(f"the figures in {source} are not usable; ask the document's owner to check them") from None
        log.info("key_figures: %s, %d figures", company, len(result.figures))
        return result

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def index_room(ctx: Context) -> str:
        """Index every document and wait until it is done. Reports progress after each document."""
        return await index_documents(served, open_document, settings.index_pause_seconds, ctx.report_progress)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def start_indexing() -> JobStatus:
        """Start indexing in the background and return a ticket at once. Ask job_status how it is going."""

        async def work(report) -> str:
            return await index_documents(served, open_document, settings.index_pause_seconds, report)

        job = jobs.start(work)
        log.info("start_indexing: job %s", job.job_id)
        return job

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def job_status(job_id: str) -> JobStatus:
        """How a background job is going. A finished job's ticket is kept for 15 minutes."""
        job = jobs.get(job_id)
        if job is None:
            raise ToolError("no job with that ticket; it may have expired. Start a new one with start_indexing")
        return job

    register_prompts(mcp, served)
    register_catalogue(mcp, served, open_document)

    return mcp


mcp = build_server()


def main() -> None:
    mcp.run()  # stdio
