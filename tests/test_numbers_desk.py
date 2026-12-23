"""The numbers desk: an agent behind a tool. It knows finance, and nothing else."""
import json

import pytest
from mcp import Client
from test_agent import StandInModel, calls, says
from test_finance import PaperStore

from larkspur.client.agent import run_agent
from larkspur.middleware import RUN_ID
from larkspur.network import for_server
from larkspur.servers.finance import build_server as build_finance
from larkspur.servers.numbers_desk import build_server

pytestmark = pytest.mark.anyio


def desk(settings, *words):
    model = StandInModel(*words)
    return build_server(settings, finance=build_finance(settings, store=PaperStore()), llm=model), model


async def test_the_desk_looks_it_up_and_shows_its_steps(settings):
    server, _ = desk(settings, calls("finance__batch_report", batch="HV-0398"), says("Seven pumps."))
    async with Client(server) as client:
        found = await client.call_tool("ask_numbers_desk", {"question": "How many pumps?"}, meta={RUN_ID: "run-1"})
    assert found.structured_content["answer"] == "Seven pumps."
    assert found.structured_content["steps"] == ['step 1: finance__batch_report {"batch": "HV-0398"}']
    for book in ("numbers-desk-local", "finance-local"):  # one question, one number, in both logbooks
        lines = (settings.audit_dir / f"{book}.jsonl").read_text(encoding="utf-8").splitlines()
        assert {json.loads(line)["run_id"] for line in lines if '"decision"' in line} == {"run-1"}


async def test_the_desk_can_t_open_a_document(settings):
    wish = calls("dataroom__read_document", document="halvenwick/contracts/supply-agreement")
    server, model = desk(settings, wish, says("I only know figures."))
    async with Client(server) as client:
        found = await client.call_tool("ask_numbers_desk", {"question": "What's in the contract?"})
    assert found.structured_content["answer"] == "I only know figures."
    heard = [message["content"] for message in model.heard if isinstance(message, dict) and message["role"] == "tool"]
    assert "There is no tool called" in heard[0]


async def test_the_lead_asks_the_desk_like_any_other_tool(settings):
    server, _ = desk(settings, calls("finance__batch_report", batch="HV-0398"), says("Seven pumps."))
    settings.agent_tools = "numbers-desk__ask_numbers_desk"
    lead = StandInModel(calls("numbers-desk__ask_numbers_desk", question="How many pumps?"), says("There are seven."))
    assert await run_agent("How many pumps?", settings, {"numbers-desk": server}, llm=lead) == "There are seven."


async def test_the_desk_has_its_own_name_and_key(settings):
    settings.numbers_desk_secret = "desk-key"
    ours = for_server(settings, "numbers-desk")
    assert (ours.server_client_id, ours.client_cert, ours.server_secret) == ("larkspur-numbers-desk", "numbers-desk", "desk-key")
