"""The caller's context: everything we can check about one request, collected in one place."""
import logging
import re
import time
from collections import deque
from contextvars import ContextVar
from datetime import UTC, datetime

from mcp.server import ServerRequestContext
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

from larkspur.middleware import RUN_ID
from larkspur.security.auth import caller
from larkspur.security.ratelimit import CircuitBreaker
from larkspur.security.regions import INSIDE, AddressBook, Region
from larkspur.settings import Settings, comma_list

log = logging.getLogger(__name__)


class CallerContext(BaseModel):
    """Who is calling, from where, and how. Nobody can change it once it's written down."""

    model_config = ConfigDict(frozen=True)

    user: str = Field(description="the person, or the AI's own account; 'local' on stdio")
    client_id: str = Field(description="the program they use")
    certificate: str | None = Field(description="the computer's certificate, as the WAF checked it")
    country: str = Field(description="where the address belongs to, as far as we know")
    region: str = Field(description="eu, us, other or unknown; 'inside' if the call didn't come through the front door")
    side: str = Field(description="quillon, halvenwick or advisor; empty if nobody has said")
    roles: tuple[str, ...] = Field(description="the jobs they have here")
    purpose: str = Field(description="what they say they need it for")
    cleared_for: tuple[str, ...] = Field(description="the purposes that somebody has agreed to")
    token_age: int = Field(description="seconds since the sign-in office wrote the token")
    calls_last_minute: int = Field(description="how often this caller asked for data in the last 60 seconds")
    run_id: str | None = Field(default=None, description="the number of the whole question, as the caller says")
    at: AwareDatetime = Field(description="when the request came in")


# The context of the request that is being answered right now. Every request has its own.
PURPOSE = "com.orrinmoor/purpose"  # the caller sends it next to the arguments, never inside them
CURRENT: ContextVar[CallerContext | None] = ContextVar("caller_context", default=None)


class Pace:
    """Counts each caller's calls in the last 60 seconds."""

    ENOUGH = 1000  # callers; with more than that, we tidy up

    def __init__(self) -> None:
        self.calls: dict[str, deque[float]] = {}

    def count(self, who: str, new: bool) -> int:
        now = time.monotonic()
        calls = self.calls.setdefault(who, deque())
        while calls and now - calls[0] > 60:
            calls.popleft()
        if new:
            calls.append(now)
        if len(self.calls) > self.ENOUGH:  # whoever hasn't called for a minute doesn't need a list any more
            self.calls = {one: times for one, times in self.calls.items() if times and now - times[-1] <= 60}
        return len(calls)


# One list of times per caller, in Valkey. In one go, so two copies can't get in each other's way.
COUNT = """
local clock = redis.call('TIME')
local now = clock[1] * 1000000 + clock[2]
redis.call('ZREMRANGEBYSCORE', KEYS[1], 0, now - 60000000)
if ARGV[1] == '1' then redis.call('ZADD', KEYS[1], now, clock[1] .. '.' .. clock[2]) end
redis.call('EXPIRE', KEYS[1], 60)
return redis.call('ZCARD', KEYS[1])
"""


class SharedPace:
    """The same count for all copies of a server together. Without Valkey, each copy counts for itself."""

    def __init__(self, settings: Settings, server: str) -> None:
        self.server, self.own = server, Pace()
        self.script = None
        if settings.valkey_url:
            valkey = Redis.from_url(settings.valkey_url, socket_timeout=0.5, retry=Retry(NoBackoff(), 0))
            self.script = valkey.register_script(COUNT)
        self.breaker = CircuitBreaker()

    async def count(self, who: str, new: bool) -> int:
        here = self.own.count(who, new)
        if self.script and self.breaker.closed():
            try:
                everywhere = await self.script(keys=[f"pace:{self.server}:{who}"], args=[int(new)])
                self.breaker.worked()
                return max(here, int(everywhere))
            except (RedisError, OSError) as error:
                self.breaker.failed()
                log.warning("counting alone, Valkey can't be reached: %s", type(error).__name__)
        return here


def certificate_name(ctx: ServerRequestContext, settings: Settings) -> str | None:
    """The name in the caller's certificate. Only the WAF has seen the certificate, so only the WAF can tell us."""
    if not settings.behind_waf or ctx.request is None:
        return None  # nobody we trust stands in front of us, so whatever the header says, we don't read it
    headers = ctx.request.headers
    if headers.get("x-ssl-client-verify") != "SUCCESS":
        return None
    names = re.findall(r"(?:^|(?<!\\),)CN=([^,]+)", headers.get("x-ssl-client-dn", ""))  # "\\," is part of a word
    return names[0] if len(names) == 1 else None  # two names on one certificate? Then we believe neither


def region_of(ctx: ServerRequestContext, settings: Settings, book: AddressBook) -> Region:
    """Where the caller is. The WAF overwrites X-Real-IP with the address that it sees, so nobody can choose it."""
    if not settings.behind_waf or ctx.request is None:
        return INSIDE
    return book.look_up(ctx.request.headers.get("x-real-ip", ""))


def look(ctx: ServerRequestContext, settings: Settings, calls: int, book: AddressBook) -> CallerContext:
    """Collect what we know about this request. Nothing in here comes from the arguments of the call."""
    token = caller()
    claims = (token.claims or {}) if token else {}
    meta = (ctx.params or {}).get("_meta") or {}
    said, run_id = meta.get(PURPOSE, ""), meta.get(RUN_ID)
    where = region_of(ctx, settings, book)
    return CallerContext(
        user=claims.get("preferred_username", "") if token else "local",
        client_id=token.client_id if token else "local",
        certificate=certificate_name(ctx, settings),
        country=where.country,
        region=where.region,
        side=claims.get("side", "") if token else settings.side,
        roles=tuple(claims.get("roles", []) if token else comma_list(settings.roles)),
        purpose=str(said) or ("" if token else settings.purpose),
        cleared_for=tuple(claims.get("purposes", []) if token else comma_list(settings.purposes)),
        token_age=max(0, int(time.time()) - claims.get("iat", 0)) if token else 0,
        calls_last_minute=calls,
        run_id=str(run_id)[:64] if run_id else None,
        at=datetime.now(UTC),
    )
