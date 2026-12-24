"""larkspur-fhir-trials: the MCP server in front of Quillon's study data. It counts and sums up; it doesn't pass on people.

Run:  uv run larkspur-fhir-trials
"""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import httpx2
from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.logs import setup_logging
from larkspur.middleware import record_requests
from larkspur.security.auth import token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings
from larkspur.stores.fhir import FhirStore, Reading

log = logging.getLogger(__name__)
READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
SMALLEST = 5  # groups with fewer people don't get a number. Our own choice, not a limit from a law
Study = Annotated[str, Field(pattern=r"^[a-z0-9]+-\d{3}$", description="a study's number, for example qb17-301")]
Person = Annotated[
    str, Field(pattern=r"^[a-z0-9]+-\d{3}-\d{3}$", description="a person's number in a study, such as qb17-301-007")
]
Sign = Annotated[Literal["heart rate", "blood pressure"], Field(description="what was measured")]


class Group(BaseModel):
    status: str
    people: str = Field(description="how many, or 'fewer than 5'")


class Overview(BaseModel):
    """A study, seen from far away."""

    study: str
    title: str
    groups: list[Group]


class Middle(Reading):
    """The median of everybody at one visit."""

    people: int = Field(description="how many people this number stands for")


@asynccontextmanager
async def hospital() -> AsyncIterator[None]:
    """Turns the hospital's troubles into one plain sentence. Its own words may contain things about people."""
    try:
        yield
    except (httpx2.HTTPError, ValueError) as error:
        log.error("fhir: %s", type(error).__name__)
        raise ToolError("the study data can't be read right now; try again in a moment") from None


def build_server(
    settings: Settings | None = None, verifier: TokenVerifier | None = None, store: FhirStore | None = None
) -> MCPServer:
    """Create the server. Tests bring their own store."""
    settings = settings or Settings()
    store = store or FhirStore(settings)

    @asynccontextmanager
    async def lifespan(server: MCPServer):
        try:
            yield
        finally:
            await store.close()

    mcp = MCPServer(
        "larkspur-fhir-trials",
        version=__version__,
        instructions="Quillon's study data: numbers about groups. Invented people. Which group got the drug is a secret.",
        lifespan=lifespan,
        middleware=[record_requests, Gate(settings, "fhir-trials")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "fhir-trials:read") if verifier else None,
    )

    @mcp.tool(annotations=READ_ONLY)
    async def study_overview(study: Study) -> Overview:
        """What a study is about, and how many people are still in it."""
        async with hospital():
            found = await store.study(study)
        if found is None:
            raise ToolError(f"there is no study {study}")
        title, counts = found
        groups = [
            Group(status=status, people=str(number) if number >= SMALLEST else f"fewer than {SMALLEST}")
            for status, number in sorted(counts.items())
        ]
        return Overview(study=study, title=title, groups=groups)

    @mcp.tool(annotations=READ_ONLY)
    async def study_vital_signs(study: Study, sign: Sign) -> list[Middle]:
        """How the heart rate or the blood pressure of a whole study developed, from visit to visit."""
        async with hospital():
            found = await store.of_study(study, sign)
        return [Middle(**one.model_dump(), people=people) for one, people in found if people >= SMALLEST]

    @mcp.tool(annotations=READ_ONLY)
    async def person_vital_signs(person: Person, sign: Sign) -> list[Reading]:
        """The measurements of one person in a study, visit by visit. Only for the study team."""
        async with hospital():
            return await store.of_person(person, sign)

    return mcp


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    build_server(settings).run()  # stdio
