"""Signed webhooks: the seal, the check at the door, the retries, and the report behind the ticket."""
import json
import time

import anyio
import httpx2
import pytest
from mcp import Client, MCPError
from pydantic import SecretStr

from larkspur.client.agent import result_text
from larkspur.mock.deal_desk import create_deal_desk
from larkspur.security import webhooks
from larkspur.security.webhooks import NotGenuine, check, headers_for, sign
from larkspur.servers.dataroom import build_server

pytestmark = pytest.mark.anyio
OLD, NEW = "whsec_b2xkLW9sZC1vbGQtb2xkLW9sZC1vbGQ=", "whsec_bmV3LW5ldy1uZXctbmV3LW5ldy1uZXc="
BODY = b'{"type": "report.completed", "data": {"job_id": "1"}}'


def door(settings, heard: list[str]) -> httpx2.AsyncClient:
    settings.deal_desk_secret = SecretStr(NEW)
    return httpx2.AsyncClient(transport=httpx2.ASGITransport(create_deal_desk(settings, show=heard.append)), base_url="https://desk")


async def test_our_seal_is_the_one_from_the_standard():
    # Made with the package "standardwebhooks" 1.0.1, from the same four things
    secret, body = "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw", b'{"test": 2432232314}'
    seal = sign(secret, "msg_p5jXN8AQM9LWM0D4loKWxJek", 1614265330, body)
    assert seal == "v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE="


async def test_the_door_opens_once_for_a_genuine_message(settings):
    heard, headers = [], headers_for([NEW], "msg_1", BODY)
    async with door(settings, heard) as http:
        answers = [await http.post("/doorbell", content=BODY, headers=headers) for _ in range(2)]
    assert [answer.status_code for answer in answers] == [204, 204]
    assert heard[0].startswith("ding dong") and heard[1].startswith("rang twice")


@pytest.mark.parametrize(
    ("headers", "body"),
    [
        (headers_for([NEW], "msg_1", BODY), BODY.replace(b"completed", b"cancelled")),
        (headers_for([OLD], "msg_1", BODY), BODY),
        (headers_for([NEW], "msg_1", BODY, timestamp=int(time.time()) - 3600), BODY),
        (headers_for([NEW], "msg_1", BODY, timestamp=int(time.time()) + 3600), BODY),
        ({}, BODY),
    ],
)
async def test_the_door_stays_closed(settings, headers, body):
    heard: list[str] = []
    async with door(settings, heard) as http:
        assert (await http.post("/doorbell", content=body, headers=headers)).status_code == 401
    assert heard[0].startswith("turned away")


async def test_two_secrets_while_we_change_them():
    both = headers_for([OLD, NEW], "msg_1", BODY)
    assert check([OLD], both, BODY) == check([NEW], both, BODY) == "msg_1"
    with pytest.raises(NotGenuine):
        check([NEW], headers_for([OLD], "msg_1", BODY), BODY)


@pytest.mark.parametrize(("answers", "tries", "delivered"), [([500, 302, 204], 3, True), ([410], 1, False), ([500] * 4, 4, False)])
async def test_we_try_again_but_not_forever(settings, monkeypatch, answers, tries, delivered):
    rang, left = [], list(answers)

    def answer(request: httpx2.Request) -> httpx2.Response:
        rang.append(request.headers["webhook-id"])
        return httpx2.Response(left.pop(0), headers={"location": "https://elsewhere.example/"})

    real = httpx2.AsyncClient
    monkeypatch.setattr(webhooks, "PAUSES", (0, 0, 0, 0))
    monkeypatch.setattr(webhooks.ssl, "create_default_context", lambda **_: True)
    monkeypatch.setattr(webhooks.httpx2, "AsyncClient", lambda **k: real(transport=httpx2.MockTransport(answer), timeout=k["timeout"]))
    settings.deal_desk_secret = SecretStr(NEW)
    assert await webhooks.ring(settings, "deal-desk", "report.completed", {"job_id": "1"}) is delivered
    assert len(rang) == tries and len(set(rang)) == 1  # one message, one number, however often we ring


async def test_a_report_behind_a_ticket(settings, monkeypatch):
    told = []

    async def ring(settings, name, event, data):
        told.append((name, event, data))

    monkeypatch.setattr("larkspur.servers.dataroom.ring", ring)
    monkeypatch.setattr("larkspur.servers.dataroom.secrets_of", lambda settings, name: [NEW])
    async with Client(build_server(settings)) as client:
        ticket = (await client.call_tool("start_report", {"company": "quillon", "notify": "deal-desk"})).structured_content
        with anyio.fail_after(10):
            while not told:
                await anyio.sleep(0.05)
        report = (await client.read_resource(f"job://{ticket['job_id']}")).contents[0].text
        with pytest.raises(MCPError, match="no finished job of yours"):
            await client.read_resource("job://somebody-elses")
    assert told == [("deal-desk", "report.completed", {"job_id": ticket["job_id"], "report": f"job://{ticket['job_id']}"})]
    assert "quillon/finance/q3-summary" in report and "halvenwick" not in report
    assert "words" not in json.dumps(told)  # the message says that it's done, not what's in it


async def test_an_address_is_not_a_name(settings):
    async with Client(build_server(settings)) as client:
        answer = await client.call_tool("start_report", {"company": "quillon", "notify": "https://elsewhere.example/"})
    assert answer.is_error and "nobody on our list" in result_text(answer)
