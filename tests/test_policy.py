"""The judge: both judges agree on every case, and no answer is a no."""
import json
from pathlib import Path

import httpx2
import pytest
from mcp import Client
from paper_judge import judge

from larkspur.client.agent import result_text
from larkspur.security.policy import Policy
from larkspur.servers.dataroom import build_server

CASES = json.loads(Path("policies/cases_test.json").read_text(encoding="utf-8"))["cases"]
for one in CASES:  # if a story doesn't say where the server stands, it stands in the EU
    one["input"].setdefault("environment", {"home": "eu"})
real_ask = Policy.ask  # before conftest.py puts the paper judge in its place


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["note"])
def test_the_paper_judge_knows_every_case(case):
    answer = judge(case["input"])
    assert answer["allow"] == case["allow"] and answer["people"] == case.get("people", answer["people"])


@pytest.mark.services
@pytest.mark.anyio
@pytest.mark.parametrize("case", CASES, ids=lambda case: case["note"])
async def test_opa_and_the_paper_judge_say_the_same(settings, case):
    real, paper = (await real_ask(Policy(settings), case["input"]))["result"], judge(case["input"])
    assert {key: sorted(value) if isinstance(value, list) else value for key, value in real.items() if key in paper} == paper


@pytest.mark.anyio
@pytest.mark.parametrize("words, status", [
    ('{"result": {"allow": false}}', 200),
    ("{}", 200),  # what OPA says to a path that doesn't exist
    ('{"result": {"allow": "true", "reasons": [], "tools": [], "readable": []}}', 200),
    ("<html>hello</html>", 200),
    ("", 500),
    (None, 0),  # nobody there
], ids=["half an answer", "no result", "a word instead of a yes", "not JSON", "an error", "asleep"])
async def test_anything_but_a_clear_yes_is_a_no(settings, monkeypatch, words, status):
    def answer(request: httpx2.Request) -> httpx2.Response:
        if words is None:
            raise httpx2.ConnectError("nobody there")
        return httpx2.Response(status, text=words)

    opa = httpx2.AsyncClient(base_url="http://opa", transport=httpx2.MockTransport(answer))
    monkeypatch.setattr(Policy, "ask", real_ask)
    monkeypatch.setattr(httpx2, "AsyncClient", lambda **options: opa)
    server = build_server(settings)
    monkeypatch.undo()
    monkeypatch.setattr(Policy, "ask", real_ask)
    async with Client(server) as client:
        refused = await client.call_tool("read_document", {"document": "shared/brief/deal-brief"})
    assert refused.is_error and "can't be checked right now" in result_text(refused)
