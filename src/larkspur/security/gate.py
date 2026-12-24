"""The gate that every request passes, in every server: first the caller's context, then the question to OPA."""
import logging
from collections.abc import Callable
from typing import Any

import anyio
from mcp import MCPError
from mcp.server import CallNext, HandlerResult, MethodMiddleware, ServerRequestContext
from mcp.types import (
    INTERNAL_ERROR, INVALID_REQUEST, CallToolResult, GetPromptResult, ListResourcesResult, ListResourceTemplatesResult,
    ListToolsResult, ReadResourceResult, TextContent,
)

from larkspur.middleware import RUN_ID, how_it_ended
from larkspur.security.attestation import PROOF
from larkspur.security.audit import Logbook
from larkspur.security.auth import caller, caller_id
from larkspur.security.context import CURRENT, CallerContext, SharedPace, look
from larkspur.security.labels import SEES, Labels, may_see
from larkspur.security.policy import DECISION, Decision, Policy
from larkspur.security.redact import redact
from larkspur.security.regions import AddressBook
from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)
DATA = ("tools/call", "resources/read", "prompts/get")  # the requests that fetch something


def refusal(ctx: ServerRequestContext, reason: str) -> CallToolResult:
    """Say no, in the form that the caller expects."""
    if ctx.method != "tools/call":
        raise MCPError(INVALID_REQUEST, reason)
    return CallToolResult(content=[TextContent(type="text", text=reason)], is_error=True)


def about(who: CallerContext) -> dict[str, Any]:
    """The caller, as the logbook remembers them."""
    facts = {"user", "client_id", "certificate", "country", "region", "side", "roles", "purpose"}  # not the address
    return who.model_dump(mode="json", include=facts)


def short(value: Any) -> Any:
    """What strangers send us is cut before it goes into the book, or somebody could fill it with one long word."""
    if isinstance(value, list | tuple):
        return [short(one) for one in value[:20]]
    return value if isinstance(value, bool | int | None) else str(value)[:200]


class Gate(MethodMiddleware):
    def __init__(self, settings: Settings, server: str, still_there: Callable[[str], bool] = lambda uri: True) -> None:
        self.settings, self.server = settings, server
        self.still_there = still_there  # what was withdrawn isn't mentioned any more
        self.pace = SharedPace(settings, server)
        self.regions = AddressBook(settings.regions_file)
        self.labels = Labels(settings.policies_dir)
        self.policy = Policy(settings)
        self.book, self.local_book = (Logbook(settings.audit_dir, name) for name in (server, f"{server}-local"))

    async def __call__(self, ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
        if ctx.request_id is None or ctx.method == "server/discover":  # a notice, or "which protocol do you speak?"
            return await call_next(ctx)
        who = look(ctx, self.settings, await self.pace.count(caller_id(), new=ctx.method in DATA), self.regions)
        decision, reason = await self.may_they(ctx, who)
        if reason or ctx.method in DATA:
            try:
                await self.write(ctx, who, "decision", self.why(ctx, decision, reason))
            except (OSError, ValueError) as error:
                log.error("the logbook can't be written: %s: %s", type(error).__name__, error)
                reason = "Turned away: this can't be written into the logbook, so it doesn't happen"
        if reason:
            return self.turn_away(ctx, who, reason)
        marker, ruling = CURRENT.set(who), DECISION.set(decision)
        view = SEES.set(lambda address: self.labels.place_of(address) in decision.readable)
        outcome = "error"
        try:
            result = await super().__call__(ctx, call_next)  # on to on_list_tools, if that's what they want
            outcome = how_it_ended(result)
            return result
        finally:
            CURRENT.reset(marker)
            DECISION.reset(ruling)
            SEES.reset(view)
            if ctx.method in DATA:
                await self.write_the_end(ctx, who, outcome)

    async def may_they(self, ctx: ServerRequestContext, who: CallerContext) -> tuple[Decision | None, str | None]:
        """The judge's decision, and the reason for a no in words for the caller."""
        if reason := self.complaint(who):
            return None, reason
        tool = self.tool(ctx)
        if tool and tool not in self.labels.tools:  # made up, or we have a tool that nobody put in the table
            return None, f"Unknown tool: {tool}"
        proof = ((ctx.params or {}).get("_meta") or {}).get(PROOF, "")
        places = [self.labels.place_of(one) for one in self.opens(ctx)]
        decision = await self.policy.decide(who, tool, places, proof if isinstance(proof, str) else "")
        if decision.allow:
            return decision, None
        reasons = "; ".join(decision.reasons) or "the answer is no"
        return decision, f"Error executing tool {tool}: {reasons}" if tool else reasons

    def tool(self, ctx: ServerRequestContext) -> str:
        return str((ctx.params or {}).get("name", "")) if ctx.method == "tools/call" else ""

    def opens(self, ctx: ServerRequestContext) -> list[str]:
        return self.labels.opened_by(ctx.method, ctx.params or {})

    async def write(self, ctx: ServerRequestContext, who: CallerContext, event: str, more: dict[str, Any]) -> None:
        """One line in the logbook. What you start yourself, over stdio, has a book of its own."""
        meta = (ctx.params or {}).get("_meta") or {}
        facts = {"event": event, "server": self.server, "request_id": ctx.request_id, "run_id": meta.get(RUN_ID)}
        line = {name: short(value) for name, value in (facts | about(who) | more).items()}
        await (self.book if caller() else self.local_book).write(line)

    def why(self, ctx: ServerRequestContext, decision: Decision | None, reason: str | None) -> dict[str, Any]:
        """What was asked, and what the answer was. Only the names of the arguments: a value may be about a person."""
        arguments = (ctx.params or {}).get("arguments") or {}
        return {
            "method": ctx.method,
            "tool": self.tool(ctx)[:80],
            "arguments": sorted(arguments)[:20],
            "opens": [address[:200] for address in self.opens(ctx)[:20]],
            "allow": reason is None,
            "reasons": list(decision.reasons) if decision else [reason],
            "people": decision.people if decision else "",
            "decision_id": decision.decision_id if decision else "",
        }

    async def write_the_end(self, ctx: ServerRequestContext, who: CallerContext, outcome: str) -> None:
        try:
            await self.write(ctx, who, "answer", {"outcome": outcome})
        except (OSError, ValueError) as error:  # then nobody gets the answer, either
            log.error("the logbook can't be written: %s: %s", type(error).__name__, error)
            raise MCPError(INTERNAL_ERROR, "this can't be written into the logbook, so there is no answer") from None

    def complaint(self, who: CallerContext) -> str | None:
        """What is wrong with this caller, or None. The token was checked at the door; this is about everything else."""
        if not who.user:
            return "Turned away: your token doesn't say who you are"
        if self.settings.behind_waf and who.certificate not in comma_list(self.settings.known_computers):
            return "Turned away: your token is fine, but it doesn't belong on this computer"
        if who.calls_last_minute > self.settings.calls_per_minute:
            return "Turned away: that's more than anybody can read; wait a minute"
        return None

    def turn_away(self, ctx: ServerRequestContext, who: CallerContext, reason: str) -> CallToolResult:
        computer, roles = who.certificate or "a computer we don't know by name", ", ".join(who.roles) or "no role"
        log.warning("%s: no to %s (%s) on %s: %s", self.server, who.user or "somebody", roles, computer, reason)
        return refusal(ctx, reason)

    async def on_list_tools(self, ctx, params, call_next) -> ListToolsResult:
        """Show only what the caller may use. The list is theirs, so nobody may keep it for others."""
        result = await call_next(ctx, params)
        result.tools = [tool for tool in result.tools if tool.name in DECISION.get().tools]
        result.cache_scope = "private"
        return result

    async def on_list_resources(self, ctx, params, call_next) -> ListResourcesResult:
        """The same for things: what you may not open isn't mentioned, and neither is what no longer exists."""
        result = await call_next(ctx, params)
        there = [thing for thing in result.resources if self.still_there(str(thing.uri))]
        result.resources = [thing for thing in there if may_see(str(thing.uri))]
        result.cache_scope = "private"
        return result

    async def on_list_resource_templates(self, ctx, params, call_next) -> ListResourceTemplatesResult:
        """A pattern is shown only if there's a place behind it that the caller may open."""
        result = await call_next(ctx, params)
        places = DECISION.get().readable

        def leads_somewhere(pattern: str) -> bool:
            start = pattern.split("{")[0]  # "plc://halls/{hall}" begins with "plc://halls/"
            return any(place.startswith(start) or start.startswith(place) for place in places)

        result.resource_templates = [one for one in result.resource_templates if leads_somewhere(one.uri_template)]
        result.cache_scope = "private"
        return result

    async def covered(self, ctx: ServerRequestContext, answer: Any) -> Any:
        """The answer without the personal data that this caller doesn't need. Reading takes a moment: in a thread."""
        personal = any(self.labels.place_of(address) in self.labels.personal for address in self.opens(ctx))
        return await anyio.to_thread.run_sync(redact, answer, DECISION.get().people, personal)

    async def on_call_tool(self, ctx, params, call_next) -> CallToolResult:
        return await self.covered(ctx, await call_next(ctx, params))

    async def on_read_resource(self, ctx, params, call_next) -> ReadResourceResult:
        return await self.covered(ctx, await call_next(ctx, params))

    async def on_get_prompt(self, ctx, params, call_next) -> GetPromptResult:
        return await self.covered(ctx, await call_next(ctx, params))
