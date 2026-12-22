"""Ready-made questions the data room offers: an analyst picks one and fills in the blanks.

The wording lives here, on the server, so every analyst and every AI app asks in the same approved way.
"""
from collections.abc import Callable
from typing import Annotated

from mcp import MCPError
from mcp.server import MCPServer
from mcp.server.mcpserver import UserMessage
from mcp.types import INVALID_PARAMS
from pydantic import Field

COMPANIES = ["quillon", "halvenwick"]

# What a reviewer looks for first, per set of rules. A first pass for a person to confirm, not legal advice.
FRAMEWORKS = {
    "gdpr": [
        "Names of people",
        "An e-mail address or a phone number",
        "Health information about a named person",
    ],
    "eu-ai-act": [
        "A source or a date a reader could trace",
        "A warning about what the data can or cannot be used for",
        "A person who is responsible",
    ],
    "dora": [
        "Outside suppliers the business depends on",
        "Networks or connected systems",
        "Recalls, outages or other incidents",
    ],
}


def one_of(argument: str, value: str, allowed: list[str]) -> None:
    """Refuse a value that is not on the list, and say what is."""
    if value not in allowed:
        raise MCPError(
            code=INVALID_PARAMS,
            message=f"{argument} must be one of: {', '.join(allowed)}",
            data={"argument": argument, "allowed": allowed},
        )


def register_prompts(mcp: MCPServer, documents: Callable[[], list[str]]) -> None:
    """Add the data room's prompts to the server. `documents` tells which ones this caller may see."""

    @mcp.prompt(title="Diligence question")
    def diligence_question(
        company: Annotated[str, Field(description="quillon or halvenwick")],
        topic: Annotated[str, Field(description="what to look into, in a few words")],
    ) -> list[UserMessage]:
        """Look into one topic at one company, with sources."""
        one_of("company", company, COMPANIES)
        if len(topic) > 200:
            raise MCPError(code=INVALID_PARAMS, message="topic must be 200 characters or fewer")
        its_documents = ", ".join(name for name in documents() if name.startswith(f"{company}/"))
        return [
            UserMessage(
                f"Look into this topic at {company}: {topic}\n\n"
                f"First call read_document for each of these documents, and wait for their text: {its_documents}. "
                "Then answer in at most four sentences, with the figures the documents give. "
                "End with one line: 'Sources:' and the names of the documents you used. Do not save a note. "
                "If the documents do not cover the topic, say so."
            )
        ]

    @mcp.prompt(title="Compliance review")
    def compliance_review(
        document: Annotated[str, Field(description="company/section/document, as list_documents shows it")],
        framework: Annotated[str, Field(description="gdpr, eu-ai-act or dora")],
    ) -> list[UserMessage]:
        """First-pass review of one document against a short checklist, for a person to confirm."""
        one_of("document", document, documents())
        one_of("framework", framework, list(FRAMEWORKS))
        checks = "\n".join(f"- {check}" for check in FRAMEWORKS[framework])
        return [
            UserMessage(
                f"Review the document {document} with this {framework} checklist:\n{checks}\n\n"
                "First call read_document and wait for its text. Then answer with one line per check: "
                "the check, then FOUND and the exact words from the document, or NOT FOUND. "
                "Do not save a note. Use only what the document says. "
                "This is a first pass for a person to confirm, not legal advice."
            )
        ]
