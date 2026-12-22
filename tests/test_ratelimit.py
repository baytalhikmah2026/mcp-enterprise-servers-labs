"""The bucket at the front desk. Valkey isn't needed: a stand-in says how many tokens are left."""
import httpx2
import pytest
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken
from starlette.responses import PlainTextResponse
from starlette.testclient import TestClient

from larkspur.client.patient import PatientTransport
from larkspur.security.ratelimit import Buckets, CircuitBreaker, RateLimit


class TwoTokens:
    """A bucket with two tokens that never fills up again."""

    burst, rate = 2, 5
    left = 2

    async def take(self, caller: str) -> tuple[bool, float]:
        self.left -= 1
        return self.left >= 0, max(self.left, 0)


def desk(buckets, user: AuthenticatedUser | None) -> TestClient:
    """A tiny application behind the rate limit, called by `user`."""
    limited = RateLimit(PlainTextResponse("hello"), buckets)

    async def app(scope, receive, send):
        await limited(scope | {"user": user}, receive, send)

    return TestClient(app)


ANALYST = AuthenticatedUser(AccessToken(token="t", client_id="desk", subject="maren", scopes=[]))


def test_the_third_request_has_to_wait():
    web = desk(TwoTokens(), ANALYST)
    assert [web.get("/").status_code for _ in range(2)] == [200, 200]
    refused = web.get("/")
    assert refused.status_code == 429
    assert refused.headers["retry-after"] == "1"
    assert refused.headers["x-ratelimit-remaining"] == "0"


def test_callers_without_a_token_are_not_counted():
    buckets = TwoTokens()
    assert desk(buckets, None).get("/").status_code == 200
    assert buckets.left == 2


@pytest.mark.anyio
async def test_our_client_waits_and_tries_again(monkeypatch):
    answers = [httpx2.Response(429, headers={"Retry-After": "0"}), httpx2.Response(200)]

    async def answer(self, request):
        return answers.pop(0)

    monkeypatch.setattr(httpx2.AsyncHTTPTransport, "handle_async_request", answer)
    async with httpx2.AsyncClient(transport=PatientTransport()) as http:
        assert (await http.get("https://localhost/")).status_code == 200


@pytest.mark.anyio
async def test_without_valkey_the_data_room_stays_open(settings):
    settings.valkey_url = "redis://localhost:1"  # nobody listens there
    buckets = Buckets(settings)
    for _ in range(4):
        assert await buckets.take("maren") == (True, settings.rate_burst)
    assert not buckets.breaker.closed()  # after three failures we stop trying for a while


def test_the_breaker_tries_again_after_its_pause():
    breaker = CircuitBreaker(limit=2, pause=0)
    breaker.failed()
    breaker.failed()
    assert breaker.closed()
