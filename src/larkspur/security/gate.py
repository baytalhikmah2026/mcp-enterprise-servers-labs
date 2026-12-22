"""The gate that every request passes, in every server: first the caller's context, then the question to OPA."""
import logging

from mcp import MCPError
from mcp.server import CallNext, HandlerResult, MethodMiddleware, ServerRequestContext
from mcp.types import INVALID_REQUEST, CallToolResult, ListResourcesResult, ListToolsResult, TextContent

from larkspur.security.auth import caller_id
from larkspur.security.context import CURRENT, CallerContext, Pace, look
from larkspur.security.labels import SEES, Labels, may_see
from larkspur.security.policy import DECISION, Policy
from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)
DATA = ("tools/call", "resources/read", "prompts/get")  # the requests that fetch something


def refusal(ctx: ServerRequestContext, reason: str) -> CallToolResult:
    """Say no, in the form that the caller expects."""
    if ctx.method != "tools/call":
        raise MCPError(INVALID_REQUEST, reason)
    return CallToolResult(content=[TextContent(type="text", text=reason)], is_error=True)


class Gate(MethodMiddleware):
    def __init__(self, settings: Settings, server: str) -> None:
        self.settings, self.server = settings, server
        self.pace = Pace()
        self.labels = Labels(settings.policies_dir)
        self.policy = Policy(settings)

    async def __call__(self, ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
        if ctx.request_id is None or ctx.method == "server/discover":  # a notice, or "which protocol do you speak?"
            return await call_next(ctx)
        who = look(ctx, self.settings, self.pace.count(caller_id(), new=ctx.method in DATA))
        if reason := self.complaint(who):
            return self.turn_away(ctx, who, reason)
        tool = str((ctx.params or {}).get("name", "")) if ctx.method == "tools/call" else ""
        if tool and tool not in self.labels.tools:  # made up, or we have a tool that nobody put in the table
            return self.turn_away(ctx, who, f"Unknown tool: {tool}")
        places = [self.labels.place_of(address) for address in self.labels.opened_by(ctx.method, ctx.params or {})]
        decision = await self.policy.decide(who, tool, places)
        if not decision.allow:
            reasons = "; ".join(decision.reasons) or "the answer is no"
            return self.turn_away(ctx, who, f"Error executing tool {tool}: {reasons}" if tool else reasons)
        marker, ruling = CURRENT.set(who), DECISION.set(decision)
        view = SEES.set(lambda address: self.labels.place_of(address) in decision.readable)
        try:
            return await super().__call__(ctx, call_next)  # on to on_list_tools, if that's what they want
        finally:
            CURRENT.reset(marker)
            DECISION.reset(ruling)
            SEES.reset(view)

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
        """The same for things: what you may not open isn't mentioned."""
        result = await call_next(ctx, params)
        result.resources = [thing for thing in result.resources if may_see(str(thing.uri))]
        result.cache_scope = "private"
        return result
