"""The judge: OPA decides, we ask. One question per request, and anything but a clear yes is a no."""
import logging
from contextvars import ContextVar
from typing import Any, Literal

import httpx2
from pydantic import BaseModel, StrictBool

from larkspur.security.context import CallerContext
from larkspur.settings import Settings

log = logging.getLogger(__name__)


class Decision(BaseModel, frozen=True):
    allow: StrictBool
    reasons: tuple[str, ...]
    tools: frozenset[str]  # the tools that this caller may use
    readable: frozenset[str]  # the places that this caller may open
    people: Literal["show", "mask", "hide"]  # how personal data leaves the building for them
    decision_id: str = ""  # OPA's own number for it, in its log and in ours


NO_JUDGE = Decision(
    allow=False,
    reasons=("the rules can't be checked right now, so the answer is no",),
    tools=frozenset(),
    readable=frozenset(),
    people="hide",
)


DECISION: ContextVar[Decision] = ContextVar("decision")  # for the request that is being answered right now


class Policy:
    def __init__(self, settings: Settings) -> None:
        self.folder, self.home = settings.policies_dir, settings.home_region
        self.http = httpx2.AsyncClient(base_url=settings.opa_url, timeout=settings.opa_seconds)

    async def ask(self, question: dict[str, Any]) -> dict[str, Any]:
        """OPA's own words. A wrong path isn't an error to OPA: it answers 200, and there's no "result" in it."""
        answer = await self.http.post("/v1/data/larkspur/access", json={"input": question})
        answer.raise_for_status()
        return answer.json()

    async def decide(self, who: CallerContext, tool: str, places: list[str | None], proof: str = "") -> Decision:
        """`proof` is the pass of the program that is calling, if it has shown one. The judge checks it, not we."""
        environment = {"home": self.home} | ({"attestation": proof} if proof else {})
        question = {"subject": who.model_dump(mode="json"), "tool": tool, "places": places, "environment": environment}
        try:
            words = await self.ask(question)
            return Decision.model_validate(words["result"] | {"decision_id": words.get("decision_id", "")})
        except (httpx2.HTTPError, KeyError, TypeError, ValueError) as error:  # no answer, no result, or not in the form we know
            log.error("no decision from OPA: %s: %s", type(error).__name__, error)
            return NO_JUDGE
