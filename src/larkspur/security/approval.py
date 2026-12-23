"""Before something leaves the house, a person says yes. And one yes sends one thing, once.

The question travels to the person through MCP itself: the server answers "I need to know something first", the client
asks the person at the screen, and sends the same call again, with the answer.
"""
import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import AcceptedElicitation, Elicit, ElicitationResult
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from larkspur.security.labels import Labels
from larkspur.security.paths import safe_path

log = logging.getLogger(__name__)
Partner = Literal["quillon", "halvenwick"]


class Approval(BaseModel):
    approve: bool = Field(description="yes, send it")


class Outbox:
    """What we send to the two companies. A file in here counts as sent: nobody gets it back."""

    def __init__(self, room: Path, folder: Path, labels: Labels) -> None:
        self.room, self.folder, self.labels = room, folder, labels

    def prepare(self, document: str, partner: Partner) -> tuple[bytes, str, Path]:
        """The document as it is right now, a short fingerprint of it, and the place where it will lie."""
        if self.labels.place_of(f"dataroom://{document}") in self.labels.stays:
            raise ToolError(f"not sent: {document} never leaves this house, whoever says yes")
        path = safe_path(self.room, f"{document}.md")
        if not path.is_file():
            raise ToolError(f"not sent: there is no document called {document!r}")
        content = path.read_bytes()
        version = hashlib.sha256(content).hexdigest()[:8]
        target = safe_path(self.folder, f"{partner}/{document.replace('/', '--')}.{version}.md")
        if target.exists():
            raise ToolError(f"not sent: {partner} already has this version of {document}")
        return content, version, target

    async def ask(self, document: str, partner: Partner) -> Elicit[Approval]:
        """The question for the person. It names what, to whom, and what follows. The model can't answer it."""
        content, version, _ = self.prepare(document, partner)
        words = len(content.decode().split())
        return Elicit(
            f"Send {document} ({words} words, version {version}) to {partner}? They keep it; you can't take it back.",
            Approval,
        )

    def send(self, document: str, partner: Partner, answer: ElicitationResult[Approval], who: str) -> str:
        """Only a clear yes counts. A closed window, a no, or a form with the box unticked: nothing is sent."""
        if not isinstance(answer, AcceptedElicitation) or not answer.data.approve:
            raise ToolError(f"not sent: nobody said yes ({answer.action})")
        content, version, target = self.prepare(document, partner)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("xb") as file:  # x: only if it isn't there yet, even if two calls arrive together
                file.write(content)
        except FileExistsError:
            raise ToolError(f"not sent: {partner} already has this version of {document}") from None
        receipt = {"document": document, "version": version, "to": partner, "by": who, "at": datetime.now(UTC).isoformat()}
        with (self.folder / "receipts.jsonl").open("a", encoding="utf-8") as book:
            book.write(json.dumps(receipt) + "\n")
        log.info("share_document: %s went to %s", document, partner)
        return f"sent {document} (version {version}) to {partner}"
