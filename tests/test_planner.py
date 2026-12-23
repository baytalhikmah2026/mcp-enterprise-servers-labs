"""Plan first, then work: what the check catches, and what happens when a step fails."""
import json

import pytest
from mcp import MCPError
from test_agent import StandInModel, says
from test_finance import PaperStore

from larkspur.client.catalog import open_catalog
from larkspur.client.planner import NoPlan, Plan, Planner, StepFailed, carry_out, problems
from larkspur.servers.finance import build_server as build_finance

pytestmark = pytest.mark.anyio
LOOK = {"id": "s1", "tool": "finance__batch_report", "arguments": {"batch": "HV-0398"}, "why": "look it up"}
MISSING = LOOK | {"arguments": {"batch": "HV-9999"}}


def plan(*steps: dict) -> Plan:
    return Plan.model_validate({"steps": list(steps)})


def writes(*steps: dict):
    return says(json.dumps({"steps": list(steps)}))


@pytest.fixture
async def planner(settings):
    settings.side = "advisor"
    async with open_catalog({"finance": build_finance(settings, store=PaperStore())}, settings) as team:
        yield Planner(settings, team, StandInModel())


@pytest.mark.parametrize(
    ("step", "complaint"),
    [
        ({"tool": "finance__cancel_batch"}, "no tool called"),
        ({"arguments": {"number": "417"}}, "no argument called number"),
        ({"arguments": {}}, "batch is missing"),
        ({"arguments": {"batch": "417"}}, "does not match"),
        ({"arguments": {"batch": "$s2.batch"}}, "doesn't come before it"),
    ],
)
async def test_a_bad_plan_is_caught_before_it_runs(planner, step, complaint):
    assert complaint in " ".join(problems(plan(LOOK | step), planner.entries))


async def test_a_step_can_use_an_earlier_answer(planner):
    again = LOOK | {"id": "s2", "arguments": {"batch": "$s1.batch"}}
    assert problems(plan(LOOK, again), planner.entries) == []
    planner.llm = StandInModel(writes(LOOK, again))
    _, answers = await planner.solve("What about HV-0398?", "run-1")
    assert answers["s2"]["pumps_delivered"] == 7


async def test_a_list_can_t_be_passed_on_as_one_value(planner):
    wrong = LOOK | {"id": "s2", "arguments": {"batch": "$s1.deliveries"}}
    assert "no single value" in problems(plan(LOOK, wrong), planner.entries)[0]


async def test_a_server_that_doesn_t_answer_is_a_failed_step(planner, monkeypatch):
    async def too_slow(*_, **__):
        raise MCPError(code=-32001, message="no answer in time")

    monkeypatch.setattr(planner.team.clients["finance"], "call_tool", too_slow)
    with pytest.raises(StepFailed, match="s1 didn't work: no answer in time"):
        await carry_out(plan(LOOK), planner.team, planner.settings, "run-1")


async def test_after_a_failure_there_is_a_second_plan(planner):
    planner.llm = StandInModel(writes(MISSING), writes(LOOK))
    _, answers = await planner.solve("What about HV-0398?", "run-1")
    assert answers["s1"]["batch"] == "HV-0398"


async def test_three_plans_are_enough(planner):
    planner.llm = StandInModel(*[writes(MISSING)] * 3)
    with pytest.raises(NoPlan):
        await planner.solve("What about HV-9999?", "run-1")
