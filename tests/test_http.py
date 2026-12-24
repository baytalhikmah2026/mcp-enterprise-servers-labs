"""The front desk: which requests get in at the network address, and which are turned away."""
import pytest
from mcp.server.auth.provider import AccessToken, TokenVerifier
from starlette.testclient import TestClient

from larkspur.servers.http import create_app

VERSION = "2026-07-28"
ADDRESS = "https://localhost:8101/mcp"
PAGE = "http://desk.orrinmoor.test"


class LetIn(TokenVerifier):
    """These tests are about the door, not about tokens: everybody is an analyst who may read."""

    async def verify_token(self, token: str) -> AccessToken:
        return AccessToken(
            token=token,
            client_id="test",
            subject="test",
            scopes=["dataroom:read"],
            resource=ADDRESS,
            claims={"preferred_username": "test", "side": "advisor", "roles": ["clean-team"]},
        )


@pytest.fixture
def web(settings):
    """The web application, running inside the test. One web page is on the list of allowed origins."""
    app = create_app(settings.model_copy(update={"allowed_origins": PAGE}), LetIn())
    with TestClient(app, "https://localhost:8101") as web:
        yield web


def call_tool(web: TestClient, tool: str, arguments: dict | None = None, token: str | None = None, **headers: str):
    """Send one tools/call by hand, with a token and extra headers if a test needs them."""
    meta = {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool, "arguments": arguments or {}, "_meta": meta},
    }
    standard = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": VERSION,
        "Mcp-Method": "tools/call",
        "Mcp-Name": tool,
    }
    if token:
        standard["Authorization"] = f"Bearer {token}"
    return web.post("/mcp", json=body, headers=standard | headers)


def list_documents(web: TestClient, **headers: str):
    return call_tool(web, "list_documents", token="any", **headers)


def test_a_normal_call_gets_an_answer(web):
    answer = list_documents(web)
    assert answer.status_code == 200
    assert len(answer.json()["result"]["structuredContent"]["result"]) == 6  # without a purpose, two of the eight stay hidden


def test_another_host_name_is_turned_away(web):
    assert list_documents(web, Host="rival.example").status_code == 421


def test_only_listed_web_pages_may_call(web):
    assert list_documents(web, Origin="http://rival.example").status_code == 403
    allowed = list_documents(web, Origin=PAGE)
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == PAGE


def test_metrics_are_readable(web):
    list_documents(web)
    assert 'larkspur_tool_calls_total{outcome="ok",tool="list_documents"}' in web.get("/metrics").text


def test_a_letter_with_a_thousand_envelopes(web):
    """An argument inside an argument inside an argument ... Opening them all costs us more than writing them costs the sender."""
    nested = "x"
    for _ in range(1000):
        nested = {"a": nested}
    assert call_tool(web, "list_documents", {"deep": nested}, token="any").status_code == 400
    assert list_documents(web).status_code == 200  # and the next caller doesn't notice
