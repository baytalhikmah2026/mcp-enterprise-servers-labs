"""Every caller gets a bucket of tokens, refilled at a steady pace. A request costs one; no token, no answer yet."""
import logging
import math
import time

from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from larkspur.settings import Settings

log = logging.getLogger(__name__)

# Runs inside Valkey in one go, so two requests at the same moment can't both take the last token.
TAKE_ONE = """
local burst, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
local clock = redis.call('TIME')
local now = clock[1] + clock[2] / 1000000
local saved = redis.call('HMGET', KEYS[1], 'tokens', 'last')
local tokens, last = tonumber(saved[1]) or burst, tonumber(saved[2]) or now
tokens = math.min(burst, tokens + (now - last) * rate)
local allowed = tokens >= 1
if allowed then tokens = tokens - 1 end
redis.call('HSET', KEYS[1], 'tokens', string.format('%.6f', tokens), 'last', string.format('%.6f', now))
redis.call('PEXPIRE', KEYS[1], math.ceil(burst / rate * 1000))
return {allowed and 1 or 0, string.format('%.6f', tokens)}
"""


class CircuitBreaker:
    """After `limit` failures in a row, stop asking for `pause` seconds. Then try again."""

    def __init__(self, limit: int = 3, pause: float = 30) -> None:
        self.limit, self.pause = limit, pause
        self.failures = 0
        self.open_until = 0.0

    def closed(self) -> bool:
        return time.monotonic() >= self.open_until

    def worked(self) -> None:
        self.failures = 0

    def failed(self) -> None:
        self.failures += 1
        if self.failures >= self.limit:
            self.open_until = time.monotonic() + self.pause


class Buckets:
    """The buckets live in Valkey, so they'd still be right if several data rooms shared them."""

    def __init__(self, settings: Settings) -> None:
        self.burst, self.rate = settings.rate_burst, settings.rate_per_second
        valkey = Redis.from_url(settings.valkey_url, socket_timeout=0.5, retry=Retry(NoBackoff(), 0))
        self.script = valkey.register_script(TAKE_ONE)
        self.breaker = CircuitBreaker()

    async def take(self, caller: str) -> tuple[bool, float]:
        """Take one token from this caller's bucket. Returns whether there was one, and how many are left."""
        if self.breaker.closed():
            try:
                allowed, left = await self.script(keys=[f"rl:{caller}"], args=[self.burst, self.rate])
                self.breaker.worked()
                return bool(allowed), float(left)
            except (RedisError, OSError) as error:
                self.breaker.failed()
                log.warning("no rate limit right now, Valkey can't be reached: %s", type(error).__name__)
        return True, self.burst  # better no limit for a while than a data room nobody can use


class RateLimit:
    """Sits right behind the sign-in: it counts callers we have checked, and never a name somebody made up."""

    def __init__(self, app: ASGIApp, buckets: Buckets) -> None:
        self.app, self.buckets = app, buckets

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        user = scope.get("user")
        if scope["type"] != "http" or not isinstance(user, AuthenticatedUser):
            await self.app(scope, receive, send)  # no valid token: the next step says 401
            return
        who = user.access_token
        allowed, left = await self.buckets.take(f"{who.client_id}:{who.subject}")

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-RateLimit-Limit"] = str(self.buckets.burst)
                headers["X-RateLimit-Remaining"] = str(int(left))
            await send(message)

        if allowed:
            await self.app(scope, receive, send_with_headers)
            return
        wait = math.ceil((1 - left) / self.buckets.rate)  # until the next token drops into the bucket
        log.warning("too many requests: %s", who.client_id)
        answer = JSONResponse({"error": "too many requests"}, status_code=429, headers={"Retry-After": str(wait)})
        await answer(scope, receive, send_with_headers)
