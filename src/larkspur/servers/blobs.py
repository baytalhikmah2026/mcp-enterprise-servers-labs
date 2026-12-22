"""larkspur-blobs: the MCP server for the deal's files. Text comes in parts; everything else comes as a pointer.

Run:  uv run larkspur-blobs          (stdio)
      uv run larkspur-http blobs     (on the network, port 8104)
"""
import logging
import math
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from botocore.exceptions import BotoCoreError, ClientError
from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from mcp.types import ResourceLink, TextContent, ToolAnnotations
from pydantic import Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import caller_side, token_rules
from larkspur.security.gate import Gate
from larkspur.security.labels import may_see
from larkspur.settings import Settings
from larkspur.stores.files import FileCard, FileStore, NoSuchFile

log = logging.getLogger(__name__)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
KEY = r"^[a-z]+(/[A-Za-z0-9][A-Za-z0-9._-]*)+$"  # folders and a name, nothing else
Key = Annotated[str, Field(pattern=KEY, max_length=200, description="as list_files shows it")]


@asynccontextmanager
async def file_store() -> AsyncIterator[None]:
    """Turns the store's troubles into one plain sentence."""
    try:
        yield
    except NoSuchFile as error:
        raise ToolError(f"there is no file {error}") from None
    except (BotoCoreError, ClientError) as error:
        log.error("file store: %s: %s", type(error).__name__, error)
        raise ToolError("the file store can't answer right now; try again in a moment") from None


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: FileStore | None = None
) -> MCPServer:
    """Create the server. Tests bring their own store."""
    settings = settings or Settings()
    store = store or FileStore(settings)

    mcp = MCPServer(
        "larkspur-blobs",
        version=__version__,
        instructions="Contracts, scans and measurements of Project Larkspur. Synthetic data only.",
        middleware=[record_requests, Gate(settings, "blobs")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "blobs:read") if verifier else None,
    )

    @mcp.tool(annotations=READ_ONLY)
    async def list_files() -> list[FileCard]:
        """Every file you may see, with its size and type."""
        async with file_store():
            cards = await store.list(caller_side(settings))
        return [card for card in cards if may_see(f"s3://{settings.s3_bucket}/{card.key}")]

    @mcp.tool(annotations=READ_ONLY, structured_output=False)
    async def fetch_file(
        key: Key, part: Annotated[int, Field(ge=1, description="long texts come in parts; 1 is the first")] = 1
    ) -> list[TextContent | ResourceLink]:
        """The text of a file, part by part. For a PDF or a picture you get a pointer to it, not the file itself."""
        async with file_store():
            card = await store.look(caller_side(settings), key)
            if card.type != "text/plain":
                log.info("fetch_file: %s: pointer only, %d bytes", key, card.size)
                link = pointer(card)
                about = f"{key} is a file of type {card.type}, {card.size} bytes. A person can open it at {link.uri}"
                return [TextContent(type="text", text=about), link]
            size = settings.max_part_bytes
            parts = max(1, math.ceil(card.size / size))
            if part > parts:
                raise ToolError(f"{key} has only {parts} part(s)")
            text = (await store.read(card, (part - 1) * size, size)).decode("utf-8", errors="replace")
        log.info("fetch_file: %s, part %d of %d", key, part, parts)
        return [TextContent(type="text", text=f"{text}\n[part {part} of {parts}]" if parts > 1 else text)]

    def pointer(card: FileCard) -> ResourceLink:
        return ResourceLink(
            type="resource_link",
            uri=f"s3://{settings.s3_bucket}/{card.key}",
            name=card.key.rsplit("/", 1)[-1],
            mime_type=card.type,
            size=card.size,
        )

    @mcp.resource("s3://{bucket}/{+key}", name="file", title="A file of the deal", mime_type="application/octet-stream")
    async def file(bucket: str, key: str) -> bytes:
        """The file itself, for programs that show it to a person."""
        try:
            if bucket != settings.s3_bucket:
                raise ToolError(f"there is no bucket {bucket}")
            async with file_store():
                card = await store.look(caller_side(settings), key)
                if card.size > settings.max_file_bytes:
                    raise ToolError(f"{key} is too large to send: {card.size} bytes, the limit is {settings.max_file_bytes}")
                return await store.read(card, 0, card.size)
        except ToolError as error:
            raise ResourceError(str(error)) from None  # resources have an error of their own

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
