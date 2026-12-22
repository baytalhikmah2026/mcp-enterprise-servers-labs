"""The front desk: which requests get in at the network address, and which are turned away."""
import pytest
from starlette.testclient import TestClient

from larkspur.servers.http import create_app

VERSION = "2026-07-28"
PAGE = "http://desk.orrinmoor.test"


@pytest.fixture
def web(settings):
    """The web application, running inside the test. One web page is on the list of allowed origins."""
    with TestClient(create_app(settings.model_copy(update={"allowed_origins": PAGE})), "http://localhost:8101") as web:
        yield web


def list_documents(web: TestClient, **headers: str):
    """Send one tools/call by hand, with extra headers if a test needs them."""
    meta = {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "list_documents", "arguments": {}, "_meta": meta},
    }
    standard = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": VERSION,
        "Mcp-Method": "tools/call",
        "Mcp-Name": "list_documents",
    }
    return web.post("/mcp", json=body, headers=standard | headers)


def test_a_normal_call_gets_an_answer(web):
    answer = list_documents(web)
    assert answer.status_code == 200
    assert len(answer.json()["result"]["structuredContent"]["result"]) == 6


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
