"""larkspur-gateway: one front door to the finance database, the research library and the file store.

Run:  uv run larkspur-http gateway   (on the network, port 8107)
"""
import base64
import logging
from typing import Annotated, Any

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ResourceError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.lake import Lake
from larkspur.middleware import record_requests
from larkspur.security.auth import token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings

log = logging.getLogger(__name__)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)


class Pointer(BaseModel):
    """Where a file is. Read it as a resource, or give the address to a person."""

    uri: str
    type: str
    size: int


class BatchFile(BaseModel):
    """Everything we know about one batch, from three places."""

    report: dict[str, Any] | None = Field(description="supplier, status, and every customer who received pumps")
    research: list[dict[str, Any]] = Field(description="passages about this kind of part")
    files: list[Pointer] = Field(description="files about this batch")
    not_available: dict[str, str] = Field(description="places without an answer, and why; what they know is missing here")


class Findings(BaseModel):
    """What the three places know about some words."""

    deliveries: list[dict[str, Any]] = Field(description="deliveries to customers with this name")
    research: list[dict[str, Any]] = Field(description="passages about the same thing")
    files: list[Pointer] = Field(description="files with these words in their name")
    not_available: dict[str, str] = Field(description="places without an answer, and why; what they know is missing here")


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, lake: Lake | None = None
) -> MCPServer:
    """Create the server. Tests bring a lake made of paper."""
    settings = settings or Settings()
    lake = lake or Lake(settings)

    mcp = MCPServer(
        "larkspur-gateway",
        version=__version__,
        instructions="One front door to Project Larkspur's systems. Synthetic data only.",
        middleware=[record_requests, Gate(settings, "gateway")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "gateway:read") if verifier else None,
    )

    def pointers(cards: list[dict[str, Any]], words: str) -> list[Pointer]:
        """The files with these words in their name."""
        return [
            Pointer(uri=f"s3://{settings.s3_bucket}/{card['key']}", type=card["type"], size=card["size"])
            for card in cards
            if words.lower() in card["key"].lower()
        ]

    @mcp.tool(annotations=READ_ONLY)
    async def batch_file(
        batch: Annotated[str, Field(pattern=r"^HV-\d{4}$", description="a batch number, for example HV-0398")],
    ) -> BatchFile:
        """Everything about one batch of pump parts: who received pumps, what our research says, and which files there are."""
        found, missing = await lake.ask_all({"finance": ("batch_report", {"batch": batch}), "blobs": ("list_files", {})})
        report = found.get("finance")
        research = []
        if report:  # only now do we know what kind of part it is
            question = f"problems with the {report['part']}"
            more, silent = await lake.ask_all({"ip-library": ("search_by_meaning", {"question": question})})
            research, missing = more.get("ip-library", []), missing | silent
        log.info("batch_file: %s, not available: %s", batch, ", ".join(missing) or "nothing")
        return BatchFile(
            report=report, research=research, files=pointers(found.get("blobs", []), batch), not_available=missing
        )

    @mcp.tool(annotations=READ_ONLY)
    async def find_in_sources(
        words: Annotated[str, Field(min_length=3, max_length=60, description="a name or a topic, in a few words")],
    ) -> Findings:
        """Look for a name or a topic in all places at once: deliveries, research and file names."""
        found, missing = await lake.ask_all(
            {
                "finance": ("customer_deliveries", {"customer": words}),
                "ip-library": ("search_by_meaning", {"question": words}),
                "blobs": ("list_files", {}),
            }
        )
        return Findings(
            deliveries=found.get("finance", []),
            research=found.get("ip-library", []),
            files=pointers(found.get("blobs", []), words),
            not_available=missing,
        )

    @mcp.resource("s3://{bucket}/{+key}", name="file", title="A file of the deal", mime_type="application/octet-stream")
    async def file(bucket: str, key: str) -> bytes:
        """The file itself. The file server decides whether you may have it."""
        try:
            async with lake.open("blobs") as blobs:
                answer = await blobs.read_resource(f"s3://{bucket}/{key}")
        except Exception as error:
            log.warning("file: %s: %s", type(error).__name__, error)
            raise ResourceError("this file isn't available") from None
        return base64.b64decode(answer.contents[0].blob)

    return mcp
