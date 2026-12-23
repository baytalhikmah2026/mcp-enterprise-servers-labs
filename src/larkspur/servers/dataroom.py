"""larkspur-dataroom: the MCP server that opens the Project Larkspur data room to AI analysts.

It speaks MCP over stdio: one JSON message per line on standard input and output.
Never print() here: standard output belongs to the protocol. Logs go to standard error.

Run:  uv run larkspur-dataroom
"""
import logging
import re
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

import anyio
import httpx2
from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver import Context, Elicit, ElicitationResult, RequestStateSecurity, Resolve
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.server.mcpserver.resources import FileResource
from mcp.server.subscriptions import InMemorySubscriptionBus, ResourcesListChanged, ResourceUpdated
from mcp.types import ToolAnnotations
from pydantic import Field

from larkspur import __version__
from larkspur.compliance import look_at_the_books
from larkspur.errors import unknown_document
from larkspur.jobs import JobRegistry, JobStatus, folder_report, index_documents
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.paging import one_page, split_parts
from larkspur.report import BooksNotInOrder, Framework, Report, write_report
from larkspur.schemas import DOCUMENT_PATTERN, Company, DocumentName, DocumentStats, KeyFigures, SearchPage
from larkspur.security.approval import Approval, Outbox, Partner
from larkspur.security.auth import caller, caller_id, need_scope, token_rules
from larkspur.security.context import CURRENT, CallerContext
from larkspur.security.crypto import CannotOpen, NoteLock
from larkspur.security.exchange import swap_token
from larkspur.security.gate import Gate
from larkspur.security.labels import Labels, may_see
from larkspur.security.paths import OutsideDataRoom, safe_path
from larkspur.security.webhooks import load_receivers, ring, secrets_of
from larkspur.servers.catalogue import register_catalogue
from larkspur.servers.figures import read_figures
from larkspur.servers.prompts import register_prompts
from larkspur.servers.search import find_lines
from larkspur.settings import Settings
from larkspur.watcher import watch_documents

log = logging.getLogger(__name__)


def document_id(room: Path, path: Path) -> str:
    """company/section/document, the same shape as the resource address."""
    return path.relative_to(room).with_suffix("").as_posix()


def first_heading(path: Path) -> str:
    """The document's first line without the leading '# ', used as its title. An empty file gets its own name."""
    lines = path.read_text(encoding="utf-8").splitlines() or [path.stem]
    return lines[0].removeprefix("# ").strip()


# document_stats may only run these functions: an allow-list, never a shell command.
REPORTS = {
    "word_count": lambda text: f"{len(text.split())} words",
    "list_sections": lambda text: "\n".join(re.findall(r"^#{1,3} (.+)$", text, re.MULTILINE)),
}
# A machine-readable "please move on" label for old tools (MCP asks for a name of our own in front)
DEPRECATED = "com.orrinmoor/deprecated"
HEALTH = "dataroom://shared/status/health"
NOTE_NAME = r"^[a-z0-9][a-z0-9-]{0,40}$"


def build_server(settings: Settings | None = None, verifier: TokenVerifier | None = None) -> MCPServer:
    """Create the server and register everything it offers. With a verifier, callers on the network need a token."""
    settings = settings or Settings()
    room = settings.dataroom_dir.resolve()
    note_lock = NoteLock(settings.notes_key.get_secret_value(), settings.notes_key_old.get_secret_value())
    outbox = Outbox(room, settings.outbox_dir, Labels(settings.policies_dir))
    # The seal on open questions. Without a key of our own, a restart or a second copy doesn't recognise them.
    key = settings.state_key.get_secret_value() or secrets.token_hex(32)
    jobs = JobRegistry(settings.job_ttl_seconds)
    events = InMemorySubscriptionBus()  # carries news from the server to everyone who subscribed

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        """From the moment the server starts until it stops: jobs can run, and changes are noticed."""
        async with jobs.running(), anyio.create_task_group() as tasks:
            if settings.watch_seconds > 0:
                tasks.start_soon(watch_documents, room, settings.watch_seconds, on_change)
            yield
            tasks.cancel_scope.cancel()

    files: dict[str, Path] = {}  # the address of every document, and where it is on the disk

    def still_there(uri: str) -> bool:
        """A document that somebody has withdrawn disappears from the list at once."""
        return uri not in files or files[uri].is_file()

    mcp = MCPServer(
        "larkspur-dataroom",
        version=__version__,
        instructions="Orrinmoor Advisory's data room for Project Larkspur. Synthetic data only.",
        lifespan=lifespan,
        subscriptions=events,
        middleware=[record_requests, Gate(settings, "dataroom", still_there)],
        log_level=None,  # larkspur.logs decides what the log looks like
        token_verifier=verifier,
        auth=token_rules(settings) if verifier else None,
        request_state_security=RequestStateSecurity(keys=[key], ttl=settings.answer_minutes * 60),
    )

    # Every Markdown document becomes a resource: dataroom://<company>/<section>/<document>
    served: list[str] = []  # only the documents that passed the check: the allow-list

    def serve(found: Path) -> bool:
        """Offer one document, if its name fits and it really is inside the data room."""
        doc = document_id(room, found)
        if not re.match(DOCUMENT_PATTERN, doc):
            log.warning("skipped %s: use small letters, digits and hyphens, as company/section/document", doc)
            return False
        try:
            path = safe_path(room, found.relative_to(room))
            title = first_heading(path)
        except (OutsideDataRoom, UnicodeDecodeError, OSError) as error:
            log.warning("skipped %s: %s", doc, error)
            return False
        mcp.add_resource(
            FileResource(
                uri=f"dataroom://{doc}",
                name=doc,
                title=title,
                mime_type="text/markdown",
                path=path,
            )
        )
        served.append(doc)
        files[f"dataroom://{doc}"] = path
        return True

    for found in sorted(room.rglob("*.md")):
        serve(found)
    log.info("data room ready: %d documents", len(served))

    @mcp.resource(HEALTH, name="health", title="Server health", mime_type="text/plain")
    def health() -> str:
        """How the data room server is doing."""
        return f"ok: {len(served)} documents, {jobs.working()} jobs working"

    @mcp.resource("compliance://audit-log", name="audit-log", title="State of the logbooks", mime_type="application/json")
    def audit_log() -> dict:
        """How many decisions the logbooks hold, and whether they fit together. Numbers only: the lines stay inside."""
        facts = look_at_the_books(settings)
        return facts.model_dump(mode="json", include={"books", "decisions", "refused", "first"})

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def compliance_report(framework: Framework) -> Report:
        """What we can prove for one law, counted by code. Quote statuses and numbers as they are; never add your own."""
        try:
            return write_report(framework, settings)
        except BooksNotInOrder as error:
            raise ToolError(f"there is no report until somebody has looked at the logbooks: {error}") from None

    async def on_change(path: Path) -> None:
        """Tell everyone who subscribed. The message says what changed; the client reads it again."""
        doc = document_id(room, path)
        if doc in served and path.is_file():  # saved again
            await events.publish(ResourceUpdated(uri=f"dataroom://{doc}"))
        elif doc in served:  # deleted
            served.remove(doc)
            await events.publish(ResourcesListChanged())  # clients that keep a list fetch it again
            await events.publish(ResourceUpdated(uri=HEALTH))
        elif path.is_file() and serve(path):  # new
            await events.publish(ResourcesListChanged())
            await events.publish(ResourceUpdated(uri=HEALTH))

    def visible() -> list[str]:
        """The documents that the caller of this request may see. Everything that names documents asks here."""
        return sorted(name for name in served if may_see(f"dataroom://{name}"))

    def open_document(document: str) -> str:
        """The text of one document, given as company/section/document."""
        try:
            path = safe_path(room, f"{document}.md")
        except OutsideDataRoom as error:
            log.warning("blocked: %s", error)
            raise ToolError(str(error)) from None
        if not path.is_file():
            raise unknown_document(document, visible())
        return path.read_text(encoding="utf-8")

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def who_am_i() -> CallerContext:
        """What the data room knows about you: your name, your computer, your side, and how you are calling."""
        return CURRENT.get()

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def list_documents() -> list[str]:
        """List every document in the data room as company/section/document."""
        documents = visible()
        log.info("list_documents: %d documents", len(documents))
        return documents

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def read_document(
        document: DocumentName,
        part: Annotated[int, Field(ge=1, description="long documents come in parts; 1 is the first")] = 1,
    ) -> str:
        """Read the full text of one data-room document: its figures, tables and notes.

        Use this to answer any question about what a document says.
        """
        parts = split_parts(open_document(document), settings.max_doc_chars)
        if part > len(parts):
            raise ToolError(f"{document} has only {len(parts)} part(s)")
        log.info("read_document: %s, part %d of %d", document, part, len(parts))
        text = parts[part - 1]
        if len(parts) > 1:
            more = f", read on with part={part + 1}" if part < len(parts) else ", the last one"
            text += f"[part {part} of {len(parts)}{more}; use search_documents to find a word in a long document]"
        return text

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def search_documents(
        query: Annotated[str, Field(min_length=2, max_length=80, description="a few words to look for")],
        cursor: Annotated[str | None, Field(description="leave out for the first page")] = None,
    ) -> SearchPage:
        """Find the lines that mention some words, in every document, a few at a time, best matches first.

        Use this when you don't know which document to read, or when a document is long.
        """
        # A letter about a person is opened by its number, never found by a name.
        documents = [name for name in visible() if "/letters/" not in name]
        hits = find_lines(query, documents, open_document)
        try:
            page, next_cursor = one_page(hits, cursor, settings.page_size)
        except ValueError:
            raise ToolError("that cursor is not one of ours; leave it out to start from the first page") from None
        log.info("search_documents: %d of %d hits", len(page), len(hits))
        return SearchPage(hits=page, total=len(hits), next_cursor=next_cursor)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False))
    def write_note(
        name: Annotated[str, Field(pattern=NOTE_NAME, description="lower-case letters, digits and dashes")],
        text: Annotated[str, Field(max_length=4000)],
    ) -> str:
        """Save an analyst's note as a new file. Existing notes are never overwritten."""
        need_scope("dataroom:write")
        notes = settings.notes_dir.resolve()
        notes.mkdir(parents=True, exist_ok=True)
        path = safe_path(notes, f"{name}.enc")
        if path.exists():
            raise ToolError(f"a note called {name!r} already exists; choose another name")
        path.write_text(note_lock.lock(name, text), encoding="utf-8")
        log.info("write_note: %s (%d characters)", name, len(text))
        return f"saved note {name!r}"

    async def ask_a_person(document: DocumentName, partner: Partner) -> Elicit[Approval]:
        """Whoever may not send anything isn't asked, either."""
        need_scope("dataroom:write")
        return await outbox.ask(document, partner)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, open_world_hint=True))
    def share_document(
        document: DocumentName,
        partner: Annotated[Partner, Field(description="the company that gets it")],
        answer: Annotated[ElicitationResult[Approval], Resolve(ask_a_person)],
    ) -> str:
        """Send one document of the data room to one of the two companies. A person is asked first."""
        need_scope("dataroom:write")
        return outbox.send(document, partner, answer, who=caller_id() or "local")

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def read_note(name: Annotated[str, Field(pattern=NOTE_NAME, description="the name it was saved under")]) -> str:
        """Read a note that an analyst saved with write_note."""
        path = safe_path(settings.notes_dir, f"{name}.enc")
        if not path.exists():
            raise ToolError(f"there is no note called {name!r}")
        try:
            return note_lock.unlock(name, path.read_text(encoding="utf-8"))
        except CannotOpen as error:
            log.error("read_note: %s", error)
            raise ToolError(f"note {name!r} can't be opened: it was changed, or its key is gone") from None

    @mcp.tool(
        annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False),
        meta={DEPRECATED: {"replacement": "document_stats_v2", "removal": "0.3.0"}},
    )
    def document_stats(report: Literal["word_count", "list_sections"], document: DocumentName) -> str:
        """Deprecated: use document_stats_v2. This tool goes away in version 0.3.0."""
        log.warning("document_stats is deprecated: use document_stats_v2")
        return REPORTS[report](open_document(document))

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def document_stats_v2(document: DocumentName) -> DocumentStats:
        """Describe a document's shape, never its content: how long it is, and its headings.

        To learn what a document says, use read_document.
        """
        text = open_document(document)
        log.info("document_stats_v2: %s", document)
        return DocumentStats(
            document=document,
            words=len(text.split()),
            lines=len(text.splitlines()),
            sections=REPORTS["list_sections"](text).splitlines(),
        )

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
        return await index_documents(visible(), open_document, settings.index_pause_seconds, ctx.report_progress)

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def start_indexing() -> JobStatus:
        """Start indexing in the background and return a ticket at once. Ask job_status how it is going."""

        documents = visible()  # decided now: the job goes on when this request is over

        async def work(report) -> str:
            return await index_documents(documents, open_document, settings.index_pause_seconds, report)

        job = jobs.start(work, caller_id())
        log.info("start_indexing: job %s", job.job_id)
        return job

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def job_status(job_id: str) -> JobStatus:
        """How a background job is going. A finished job's ticket is kept for 15 minutes."""
        job = jobs.get(job_id, caller_id())
        if job is None:
            raise ToolError("no job with that ticket; it may have expired. Start a new one")
        return job

    # It changes nothing here, but it can ring at somebody else's door, so it isn't "read only".
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=True))
    async def start_report(
        company: Company,
        notify: Annotated[str, Field(max_length=40, description="who hears about it when it's done; empty: nobody")] = "",
    ) -> JobStatus:
        """Start a report about everything in one company's folder. Returns a ticket; the report is at job://<job_id>."""
        receivers = load_receivers(settings.receivers_file)
        if notify and notify not in receivers:
            raise ToolError(f"nobody on our list is called {notify!r}; there is: {', '.join(receivers) or 'nobody'}")
        if notify and not secrets_of(settings, notify):
            raise ToolError(f"we share no secret with {notify}, so we can't ring there")
        documents = [name for name in visible() if name.startswith(f"{company}/")]  # decided now, for this caller

        async def work(report) -> str:
            return await folder_report(company, documents, open_document, settings.index_pause_seconds, report)

        async def tell(job: JobStatus) -> None:
            await ring(settings, notify, f"report.{job.status}", {"job_id": job.job_id, "report": f"job://{job.job_id}"})

        job = jobs.start(work, caller_id(), then=tell if notify else None)
        log.info("start_report: job %s", job.job_id)
        return job

    @mcp.resource("job://{job_id}", name="job-result", title="What a job has produced", mime_type="text/markdown")
    def job_result(job_id: str) -> str:
        """The result of a finished job. Only for the caller who started it."""
        job = jobs.get(job_id, caller_id())
        if job is None or job.result is None:
            raise ResourceNotFoundError(f"there is no finished job of yours with the number {job_id}")
        return job.result

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True))
    async def partner_filing(company: Company) -> str:
        """What the public company register RegisterLink says about a company: its name, accounts and open charges."""
        who = caller()
        if who is None:
            raise ToolError("RegisterLink wants to know who is asking; use the data room's network address")
        try:
            token = await swap_token(settings, who.token, "partner:read")
            async with httpx2.AsyncClient(base_url=settings.partner_address or settings.partner_url, timeout=5) as partner:
                answer = await partner.get(f"/filings/{company}", headers={"Authorization": f"Bearer {token}"})
                answer.raise_for_status()
        except httpx2.HTTPError as error:
            log.warning("partner_filing: %s %s", type(error).__name__, error)
            raise ToolError("RegisterLink can't be asked right now; answer without it") from None
        log.info("partner_filing: %s", company)
        return answer.text

    register_prompts(mcp, visible)
    register_catalogue(mcp, visible, open_document)

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
