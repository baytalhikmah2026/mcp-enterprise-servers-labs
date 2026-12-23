"""Nothing leaves the house without a person's yes, and one yes sends one thing, once."""
import json
from functools import partial

import pytest
from mcp import Client, MCPError
from mcp.types import CallToolResult, ElicitResult
from pydantic import SecretStr
from test_sides import signed_in

from larkspur.client.agent import result_text
from larkspur.servers.dataroom import build_server

pytestmark = pytest.mark.anyio
BRIEF = {"document": "shared/brief/deal-brief", "partner": "quillon"}


class Person:
    """Somebody at the screen who always gives the same answer, and remembers the questions."""

    def __init__(self, action: str, **content: bool) -> None:
        self.answer, self.questions = ElicitResult(action=action, content=content or None), []

    async def __call__(self, context, params) -> ElicitResult:
        self.questions.append(params.message)
        return self.answer


def sent(settings) -> list[str]:
    return [path.name for path in settings.outbox_dir.rglob("*.md")] if settings.outbox_dir.exists() else []


async def share(settings, person, **changes) -> str:
    async with Client(build_server(settings), elicitation_callback=person) as client:
        return result_text(await client.call_tool("share_document", BRIEF | changes))


async def test_a_yes_sends_it_once(settings):
    person = Person("accept", approve=True)
    assert "sent shared/brief/deal-brief" in await share(settings, person)
    assert "to quillon? They keep it" in person.questions[0]
    assert "already has this version" in await share(settings, person)
    assert len(person.questions) == 1  # nobody is asked about something that can't happen
    assert len(sent(settings)) == 1
    receipt = json.loads((settings.outbox_dir / "receipts.jsonl").read_text(encoding="utf-8"))
    assert receipt["to"] == "quillon"


@pytest.mark.parametrize("person", [
    Person("decline"), Person("cancel"), Person("accept", approve=False)
], ids=["no", "closed the window", "sent the form, but not ticked"])
async def test_anything_but_a_yes_sends_nothing(settings, person):
    assert "nobody said yes" in await share(settings, person)
    assert not sent(settings)


async def test_a_client_that_can_t_ask_sends_nothing(settings):
    async with Client(build_server(settings)) as client:
        with pytest.raises(MCPError):
            await client.call_tool("share_document", BRIEF)
    assert not sent(settings)


async def test_who_may_not_send_isn_t_asked(settings, monkeypatch):
    office = {"iss": "https://office", "preferred_username": "maren", "side": "advisor", "roles": ["advisor-lead"]}
    signed_in(monkeypatch, office, subject="maren", scopes=["dataroom:read"])
    person = Person("accept", approve=True)
    assert "it needs the scope dataroom:write" in await share(settings, person)
    assert not person.questions and not sent(settings)


async def test_some_documents_aren_t_a_question(settings):
    person = Person("accept", approve=True)
    assert "never leaves this house" in await share(settings, person, document="halvenwick/contracts/supply-agreement")
    assert not person.questions and not sent(settings)


async def test_the_model_can_t_answer_for_the_person(settings):
    async with Client(build_server(settings)) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        assert set(tools["share_document"].input_schema["properties"]) == {"document", "partner"}
    assert "nobody said yes" in await share(settings, Person("decline"), answer={"approve": True})
    assert not sent(settings)


async def ask_and_answer(first, second, change=lambda: None, **changes) -> str:
    """The question comes from one server, and the yes goes to another: a copy, or the same one after a restart."""
    async with Client(first, elicitation_callback=Person("decline")) as client:
        asked = await client.session.call_tool("share_document", BRIEF, allow_input_required=True)
    change()
    answers = {key: ElicitResult(action="accept", content={"approve": True}) for key in asked.input_requests}
    async with Client(second, elicitation_callback=Person("decline")) as client:
        try:
            answer = await client.session.call_tool(
                "share_document", BRIEF | changes,
                input_responses=answers, request_state=asked.request_state, allow_input_required=True,
            )
        except MCPError as error:
            return str(error)
    return result_text(answer) if isinstance(answer, CallToolResult) else "asked again"


@pytest.fixture
def one_key(settings):
    settings.state_key = SecretStr("0123456789abcdef" * 4)
    return settings


async def test_a_copy_with_the_same_key_goes_on_where_the_other_stopped(one_key):
    assert "sent shared" in await ask_and_answer(build_server(one_key), build_server(one_key))


async def test_a_copy_with_another_key_doesn_t_know_the_question(settings):
    assert "requestState" in await ask_and_answer(build_server(settings), build_server(settings))
    assert not sent(settings)


async def test_a_yes_for_one_company_is_no_yes_for_the_other(one_key):
    assert "requestState" in await ask_and_answer(build_server(one_key), build_server(one_key), partner="halvenwick")
    assert not sent(one_key)


async def test_when_the_document_has_changed_the_person_is_asked_again(one_key):
    brief = one_key.dataroom_dir / "shared/brief/deal-brief.md"
    change = partial(brief.write_text, "# Something else entirely", encoding="utf-8")
    assert await ask_and_answer(build_server(one_key), build_server(one_key), change) == "asked again"
    assert not sent(one_key)
