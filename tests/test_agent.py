"""The agent's loop, with a stand-in for the model: same loop, answers we wrote ourselves."""
from types import SimpleNamespace

import pytest
from ollama import Message

from larkspur.client.agent import run_agent
from larkspur.servers.dataroom import build_server

pytestmark = pytest.mark.anyio


class StandInModel:
    """Says its lines in order, whatever it is asked, and remembers the conversation."""

    def __init__(self, *lines: Message) -> None:
        self.lines = list(lines)
        self.heard: list = []

    async def chat(self, messages, **_):
        self.heard = list(messages)
        return SimpleNamespace(message=self.lines.pop(0), done_reason="stop")


def says(text: str) -> Message:
    return Message(role="assistant", content=text)


def calls(tool: str, **arguments) -> Message:
    function = Message.ToolCall.Function(name=tool, arguments=arguments)
    return Message(role="assistant", tool_calls=[Message.ToolCall(function=function)])


async def ask(settings, *lines: Message) -> tuple[str, StandInModel]:
    model = StandInModel(*lines)
    answer = await run_agent("a question", settings, server=build_server(settings), llm=model)
    return answer, model


async def test_tool_result_goes_back_to_the_model(settings):
    answer, model = await ask(settings, calls("key_figures", company="quillon"), says("It grew."))
    assert answer == "It grew."
    assert '"change_from_q2_percent":6.1' in model.heard[-1]["content"].replace(" ", "")


async def test_same_refused_call_twice_stops_the_loop(settings):
    wrong = calls("read_document", document="quillon/finance/q9-summary")
    answer, _ = await ask(settings, wrong, wrong)
    assert answer.startswith("Stopped: the model asked twice")


async def test_a_hidden_tool_is_not_called(settings):
    answer, model = await ask(settings, calls("write_note", name="x", text="y"), says("All right."))
    assert "There is no tool called 'write_note'" in model.heard[-1]["content"]
    assert not settings.notes_dir.exists()
