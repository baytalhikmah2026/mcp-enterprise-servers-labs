"""The gate that every request passes, in every server: first the caller's context, then the question "may they?"."""
import logging

from mcp import MCPError
from mcp.server import CallNext, HandlerResult, ServerRequestContext
from mcp.types import INVALID_REQUEST, CallToolResult, TextContent

from larkspur.security.auth import caller_id
from larkspur.security.context import CURRENT, CallerContext, Pace, look
from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)
DATA = ("tools/call", "resources/read", "prompts/get")  # the requests that fetch something


def refusal(ctx: ServerRequestContext, reason: str) -> CallToolResult:
    """Say no, in the form that the caller expects."""
    if ctx.method != "tools/call":
        raise MCPError(INVALID_REQUEST, reason)
    return CallToolResult(content=[TextContent(type="text", text=f"Turned away: {reason}")], is_error=True)


class Gate:
    def __init__(self, settings: Settings, server: str) -> None:
        self.settings, self.server = settings, server
        self.pace = Pace()

    async def __call__(self, ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
        if ctx.request_id is None or ctx.method == "server/discover":  # a notice, or "which protocol do you speak?"
            return await call_next(ctx)
        who = look(ctx, self.settings, self.pace.count(caller_id(), new=ctx.method in DATA))
        marker = CURRENT.set(who)
        try:
            if reason := self.complaint(who):
                computer = who.certificate or "a computer we don't know by name"
                log.warning("%s: refused %s on %s: %s", self.server, who.user or "somebody", computer, reason)
                return refusal(ctx, reason)
            return await call_next(ctx)
        finally:
            CURRENT.reset(marker)

    def complaint(self, who: CallerContext) -> str | None:
        """What is wrong with this caller, or None. The token was checked at the door; this is about everything else."""
        if not who.user:
            return "your token doesn't say who you are"
        if self.settings.behind_waf and who.certificate not in comma_list(self.settings.known_computers):
            return "your token is fine, but it doesn't belong on this computer"
        if who.calls_last_minute > self.settings.calls_per_minute:
            return "that's more than anybody can read; wait a minute"
        return None
