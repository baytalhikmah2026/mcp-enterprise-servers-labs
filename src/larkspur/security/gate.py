"""The gate that every request passes, in every server: first the caller's context, then the question "may they?"."""
import logging

from mcp import MCPError
from mcp.server import CallNext, HandlerResult, MethodMiddleware, ServerRequestContext
from mcp.types import INVALID_REQUEST, CallToolResult, ListResourcesResult, ListToolsResult, TextContent

from larkspur.security.auth import caller_id
from larkspur.security.context import CURRENT, CallerContext, Pace, look
from larkspur.security.labels import SEES, Labels
from larkspur.security.roles import Roles
from larkspur.security.rules import why_not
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
        self.roles = Roles(settings.policies_dir)
        self.labels = Labels(settings.policies_dir)

    async def __call__(self, ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
        if ctx.request_id is None or ctx.method == "server/discover":  # a notice, or "which protocol do you speak?"
            return await call_next(ctx)
        who = look(ctx, self.settings, self.pace.count(caller_id(), new=ctx.method in DATA), self.roles.known)
        marker, view = CURRENT.set(who), SEES.set(lambda address: self.no_to(who, address) is None)
        try:
            if reason := self.complaint(who) or self.not_their_job(ctx, who) or self.not_theirs(ctx, who):
                computer = who.certificate or "a computer we don't know by name"
                roles = ", ".join(who.roles) or "no role"
                log.warning("%s: no to %s (%s) on %s: %s", self.server, who.user or "somebody", roles, computer, reason)
                return refusal(ctx, reason)
            return await super().__call__(ctx, call_next)  # on to on_list_tools, if that's what they want
        finally:
            CURRENT.reset(marker)
            SEES.reset(view)

    def complaint(self, who: CallerContext) -> str | None:
        """What is wrong with this caller, or None. The token was checked at the door; this is about everything else."""
        if not who.user:
            return "Turned away: your token doesn't say who you are"
        if self.settings.behind_waf and who.certificate not in comma_list(self.settings.known_computers):
            return "Turned away: your token is fine, but it doesn't belong on this computer"
        if who.calls_last_minute > self.settings.calls_per_minute:
            return "Turned away: that's more than anybody can read; wait a minute"
        if not who.roles:
            return "Turned away: nobody has given you a role here"
        return None

    def not_their_job(self, ctx: ServerRequestContext, who: CallerContext) -> str | None:
        """Why this caller may not use this tool, or None if they may."""
        if ctx.method != "tools/call":
            return None
        tool = (ctx.params or {}).get("name")
        if tool not in self.roles.tools:  # made up, or we have a tool that nobody put in the table
            return f"Unknown tool: {tool}"
        if not self.roles.may_use(who.roles, tool):
            return f"Error executing tool {tool}: your role doesn't include this tool"
        return None

    def no_to(self, who: CallerContext, address: str) -> str | None:
        """Why this caller may not open this address, or None if they may."""
        return why_not(who, self.labels.table.get(self.labels.place_of(address)))

    def not_theirs(self, ctx: ServerRequestContext, who: CallerContext) -> str | None:
        """Why this caller may not open the thing they ask for, or None if they may."""
        for address in self.labels.opened_by(ctx.method, ctx.params or {}):
            if reason := self.no_to(who, address):
                return f"Error executing tool {ctx.params['name']}: {reason}" if ctx.method == "tools/call" else reason
        return None

    async def on_list_tools(self, ctx, params, call_next) -> ListToolsResult:
        """Show only what the caller may use. The list is theirs, so nobody may keep it for others."""
        result = await call_next(ctx, params)
        result.tools = [tool for tool in result.tools if self.roles.may_use(CURRENT.get().roles, tool.name)]
        result.cache_scope = "private"
        return result

    async def on_list_resources(self, ctx, params, call_next) -> ListResourcesResult:
        """The same for things: what you may not open isn't mentioned."""
        result = await call_next(ctx, params)
        result.resources = [thing for thing in result.resources if SEES.get()(str(thing.uri))]
        result.cache_scope = "private"
        return result
