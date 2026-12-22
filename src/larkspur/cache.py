"""A shelf next to the door: answers we fetched a moment ago, kept in Valkey for a while."""
import hashlib
import json
import logging
import random
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic_core import from_json, to_json
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

from larkspur import __version__
from larkspur.metrics import CACHE_REQUESTS
from larkspur.security.auth import caller
from larkspur.security.ratelimit import CircuitBreaker
from larkspur.settings import Settings

log = logging.getLogger(__name__)
MINUTE, HOUR = 60, 3600


class Cache:
    """One server's part of the shelf. Without an address, or with Valkey asleep, everything still works: only slower."""

    def __init__(self, settings: Settings, server: str, shelf: Any = None) -> None:
        self.server = server
        self.shelf = shelf  # tests bring their own
        if shelf is None and settings.cache_url:
            self.shelf = Redis.from_url(settings.cache_url, socket_timeout=0.5, retry=Retry(NoBackoff(), 0))
        self.breaker = CircuitBreaker()

    def label(self, side: str, question: str, values: tuple) -> str:
        """What is written on the jar. Everything that could change the answer has to be in here."""
        who = caller()
        rights = sorted(who.scopes) if who else []
        what = json.dumps([__version__, question, values, rights], separators=(",", ":"))
        return f"cache:{self.server}:{side}:{hashlib.sha256(what.encode()).hexdigest()}"

    async def cached(self, side: str, question: str, *values: str, seconds: int, fetch: Callable[[], Awaitable]) -> Any:
        """The answer from the shelf, or a fresh one that goes on the shelf for next time."""
        label = self.label(side, question, values)
        saved = await self.ask("get", label)
        if saved is not None:
            CACHE_REQUESTS.labels(self.server, "hit").inc()
            return from_json(saved)
        CACHE_REQUESTS.labels(self.server, "miss").inc()
        answer = await fetch()  # if this fails, nothing is kept
        if answer:  # "nothing found" isn't kept either: it may be there a minute from now
            # A little extra time, different for each jar, so that they don't all run out at the same moment
            await self.ask("set", label, to_json(answer), ex=seconds + random.randint(0, seconds // 10))
        return answer

    async def ask(self, command: str, *values: Any, **options: Any) -> Any:
        """Talk to Valkey. Any trouble with it counts as "not on the shelf"."""
        if self.shelf is None or not self.breaker.closed():
            return None
        try:
            answer = await getattr(self.shelf, command)(*values, **options)
            self.breaker.worked()
            return answer
        except RedisError as error:
            self.breaker.failed()
            log.warning("no shelf today, asking the source: %s", type(error).__name__)
            return None
