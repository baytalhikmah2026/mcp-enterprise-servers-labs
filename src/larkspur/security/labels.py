"""The map: which tools we have, and in which place an address lies. OPA knows who may go there."""
import json
import re
from collections.abc import Callable
from contextvars import ContextVar
from pathlib import Path
from typing import Any

PLAIN = re.compile(r"[a-z0-9]+://[A-Za-z0-9._/-]+(\?version=[0-9]+)?")  # one spelling per address: no %2F, no spaces


class Labels:
    def __init__(self, folder: Path) -> None:
        table = json.loads((folder / "data.json").read_text(encoding="utf-8"))
        self.touches: dict[str, str] = table["touches"]  # a tool or prompt, and the address it opens
        self.tools = frozenset(table["tools"])
        self.personal = {place for place, label in table["labels"].items() if label["sensitivity"] == "personal"}
        closed = ("personal", "clean-team")  # what never goes to the other company, not even with a yes
        self.stays = {place for place, label in table["labels"].items() if label["sensitivity"] in closed}
        self.places = sorted(table["labels"], key=len, reverse=True)  # the most exact place first

    def place_of(self, address: str) -> str | None:
        """The most exact place on our map that this address lies in, or None if it isn't on the map."""
        if not PLAIN.fullmatch(address) or ".." in address:
            return None
        whole = address.split("?")[0].rstrip("/") + "/"
        return next((place for place in self.places if whole.startswith(place)), None)

    def opened_by(self, method: str, params: dict[str, Any]) -> list[str]:
        """The addresses that this request wants to open."""
        if method == "resources/read":
            return [str(params.get("uri", ""))]
        if method == "subscriptions/listen":
            return list((params.get("notifications") or {}).get("resourceSubscriptions") or [])
        if method not in ("tools/call", "prompts/get") or params.get("name") not in self.touches:
            return []
        try:
            return [self.touches[params["name"]].format(**params.get("arguments") or {})]
        except KeyError:  # an argument is missing; the tool will say which one
            return []


# May the caller of this request see the thing at this address? The gate fills it in. Without a gate: no.
SEES: ContextVar[Callable[[str], bool]] = ContextVar("sees", default=lambda address: False)


def may_see(address: str) -> bool:
    return SEES.get()(address)
