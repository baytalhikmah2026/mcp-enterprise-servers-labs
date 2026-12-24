"""The gate: what it knows about a caller, and whom it turns away although their token is good."""
import anyio
import pytest
from starlette.testclient import TestClient
from test_auth import token, verifier  # noqa: F401  (a fixture from there)
from test_http import call_tool

from larkspur.security.context import Pace, SharedPace
from larkspur.servers.http import create_app

OUR_COMPUTER = {"X-SSL-Client-Verify": "SUCCESS", "X-SSL-Client-DN": "CN=agent", "X-Real-IP": "192.0.2.44"}


@pytest.fixture
def front(settings, verifier):  # noqa: F811
    """The data room as it runs behind the WAF. The tests play the WAF: they write its headers."""
    settings = settings.model_copy(update={"behind_waf": True, "calls_per_minute": 3})
    with TestClient(create_app(settings, verifier), "https://localhost:8101") as web:
        yield web


def ask(web, tool="who_am_i", token=None, **headers) -> dict:
    return call_tool(web, tool, token=token, **headers).json()["result"]


def test_the_context_says_who_and_from_where(front, settings):
    who = ask(front, token=token(settings, side="quillon"), **OUR_COMPUTER)["structuredContent"]
    assert (who["user"], who["client_id"], who["certificate"], who["side"]) == ("ada", "larkspur-agent", "agent", "quillon")
    assert who["token_age"] < 5 and who["calls_last_minute"] == 1


@pytest.mark.parametrize(
    "headers",
    [{}, OUR_COMPUTER | {"X-SSL-Client-DN": "O=x\\,CN=agent,CN=guest"}, OUR_COMPUTER | {"X-SSL-Client-Verify": "FAILED"}],
    ids=["no certificate", "another computer", "a certificate that failed the check"],
)
def test_a_good_token_on_the_wrong_computer(front, settings, headers):
    answer = ask(front, token=token(settings), **headers)
    assert answer["isError"] and "doesn't belong on this computer" in answer["content"][0]["text"]


def test_without_a_waf_nobody_reads_the_header(settings, verifier):  # noqa: F811
    with TestClient(create_app(settings, verifier), "https://localhost:8101") as web:
        who = ask(web, token=token(settings), **OUR_COMPUTER)["structuredContent"]
    assert who["certificate"] is None


def test_made_up_names_stay_out_of_the_metrics(front, settings):
    ask(front, "a_name_i_made_up", token=token(settings), **OUR_COMPUTER | {"X-SSL-Client-DN": "CN=guest"})
    numbers = front.get("/metrics").text
    assert 'outcome="turned_away",tool="unknown"' in numbers and "a_name_i_made_up" not in numbers


def test_a_token_without_a_name(front, settings):
    assert "who you are" in ask(front, token=token(settings, preferred_username=""), **OUR_COMPUTER)["content"][0]["text"]


def test_too_many_calls_in_a_minute(front, settings):
    answers = [ask(front, token=token(settings), **OUR_COMPUTER)["isError"] for _ in range(4)]
    others = ask(front, token=token(settings, sub="analyst-2"), **OUR_COMPUTER)["isError"]
    assert answers == [False, False, False, True] and not others


def test_the_pace_forgets_after_a_minute(monkeypatch):
    pace, now = Pace(), [0.0]
    monkeypatch.setattr("larkspur.security.context.time.monotonic", lambda: now[0])
    assert [pace.count("ada", new=True) for _ in range(3)] == [1, 2, 3]
    now[0] = 61
    assert pace.count("ada", new=False) == 0


def test_the_pace_forgets_people_who_never_come_back(monkeypatch):
    pace, now = Pace(), [0.0]
    monkeypatch.setattr("larkspur.security.context.time.monotonic", lambda: now[0])
    for person in range(Pace.ENOUGH):
        pace.count(f"visitor {person}", new=True)
    now[0] = 61
    assert pace.count("ada", new=True) == 1 and list(pace.calls) == ["ada"]


def test_without_valkey_each_copy_counts_for_itself(settings):
    pace = SharedPace(settings.model_copy(update={"valkey_url": "redis://localhost:1"}), "dataroom")

    async def three_calls():
        return [await pace.count("ada", new=True) for _ in range(3)]

    assert anyio.run(three_calls) == [1, 2, 3]
