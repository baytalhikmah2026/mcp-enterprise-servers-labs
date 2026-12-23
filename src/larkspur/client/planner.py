"""larkspur-plan: first a plan, then the work. The model writes the plan, code checks it, and code carries it out.

Run:  uv run larkspur-plan "Which customers are hit if the supplier of batch HV-0417 drops out?"
      uv run larkspur-plan --file examples/plans/recall.json      a plan that a person has written
"""
import argparse
import json
import logging
import re
from pathlib import Path
from typing import Any
from uuid import uuid4

import anyio
from jsonschema import Draft202012Validator
from mcp import MCPError
from ollama import AsyncClient
from pydantic import BaseModel, Field, ValidationError

from larkspur.client.catalog import Catalog, Entry, load_servers, open_catalog
from larkspur.client.connection import result_text
from larkspur.llm import get_llm
from larkspur.middleware import RUN_ID
from larkspur.security.context import PURPOSE
from larkspur.security.guards import fence
from larkspur.settings import Settings, comma_list

MOST_STEPS = 6
ANSWER_OF = re.compile(r"\$(s\d)\.(\w+)")  # $s1.supplier: the field "supplier" in the answer to step s1
PLANNER = """You write a plan. You don't answer the question yourself.
Each step calls one of these tools with its arguments:
{tools}

Rules:
- Use as few steps as possible, at most {most}. Number them s1, s2, s3.
- If a step needs something from the answer to an earlier step, write $s1.field instead of guessing the value.
- Take names and numbers from the question exactly as they are written."""
WRITER = "Answer the question in two or three sentences, only from these results. Name every customer and every number."


class Step(BaseModel):
    id: str = Field(pattern=r"^s\d$")
    tool: str
    arguments: dict[str, str]
    why: str = Field(max_length=200)


class Plan(BaseModel):
    steps: list[Step] = Field(min_length=1, max_length=MOST_STEPS)


class StepFailed(Exception):
    """A step didn't work. The text says which one, and why."""


class NoPlan(Exception):
    """There's no plan that we'd let run. The text says why."""


def answer_fields(entry: Entry) -> dict[str, dict]:
    """What the tool's answer consists of, as its server has promised."""
    return (entry.tool.output_schema or {}).get("properties", {})


def describe(entry: Entry) -> str:
    """One line about a tool: what goes in, what comes out, what it's for."""
    inside = ", ".join(entry.tool.input_schema.get("properties", {}))
    about = (entry.tool.description or "").splitlines()[0]
    return f"- {entry.name}({inside}) -> {', '.join(answer_fields(entry))}: {about}"


def form(entries: list[Entry]) -> dict:
    """The shape that the model has to fill in. The tool is a choice from our list, so it can't invent one."""
    schema = Plan.model_json_schema()
    schema["$defs"]["Step"]["properties"]["tool"]["enum"] = [entry.name for entry in entries]
    return schema


def problems(plan: Plan, entries: dict[str, Entry]) -> list[str]:
    """Everything that's wrong with a plan, before a single step has run. An empty list means: go."""
    found, earlier = [], {}
    for step in plan.steps:
        if step.id in earlier:
            found.append(f"{step.id}: there are two steps with this number")
        if step.tool not in entries:
            found.append(f"{step.id}: there is no tool called {step.tool}")
            continue
        schema = entries[step.tool].tool.input_schema
        known = schema.get("properties", {})
        found += [f"{step.id}: {step.tool} has no argument called {name}" for name in step.arguments if name not in known]
        found += [f"{step.id}: the argument {name} is missing" for name in schema.get("required", []) if name not in step.arguments]
        for name, value in step.arguments.items():
            if reference := ANSWER_OF.fullmatch(value):
                source, field = reference.groups()
                if source not in earlier:
                    found.append(f"{step.id}: it needs {source}, which doesn't come before it")
                elif answer_fields(earlier[source]).get(field, {}).get("type") not in ("string", "integer", "number"):
                    found.append(f"{step.id}: the answer to {source} has no single value called {field}")
            elif name in known:
                rules = known[name] | {"$defs": schema.get("$defs", {})}
                found += [f"{step.id}: {name}: {error.message}" for error in Draft202012Validator(rules).iter_errors(value)]
        earlier[step.id] = entries[step.tool]
    return found


async def take_step(step: Step, answers: dict[str, Any], team: Catalog, settings: Settings, run_id: str) -> Any:
    """One step. What it needs from an earlier one is filled in by code, letter by letter."""
    arguments = {}
    for name, value in step.arguments.items():
        reference = ANSWER_OF.fullmatch(value)
        arguments[name] = str(answers[reference[1]][reference[2]]) if reference else value
    entry = team.find(step.tool)
    print(f"  {step.id}  {step.tool} {json.dumps(arguments, ensure_ascii=False)}")
    try:
        answer = await team.clients[entry.server].call_tool(
            entry.tool.name, arguments, read_timeout_seconds=settings.tool_timeout_seconds,
            meta={RUN_ID: run_id, PURPOSE: settings.purpose},
        )
    except (MCPError, RuntimeError) as error:  # too slow, gone, or not in the form that the server promises
        raise StepFailed(f"{step.id} didn't work: {error}") from None
    if answer.is_error:
        raise StepFailed(f"{step.id} didn't work: {result_text(answer)}")
    return answer.structured_content or {"text": result_text(answer)}


async def carry_out(plan: Plan, team: Catalog, settings: Settings, run_id: str) -> dict[str, Any]:
    """One step after the other. The first one that fails stops the plan."""
    answers: dict[str, Any] = {}
    for step in plan.steps:
        answers[step.id] = await take_step(step, answers, team, settings, run_id)
    return answers


class Planner:
    def __init__(self, settings: Settings, team: Catalog, llm: AsyncClient) -> None:
        self.settings, self.team, self.llm = settings, team, llm
        self.entries = {entry.name: entry for entry in team.chosen(settings.agent_tools)}

    async def write(self, question: str, remarks: list[str]) -> Plan:
        """Ask the model for a plan. `remarks` is what was wrong with the last one."""
        rules = PLANNER.format(tools="\n".join(map(describe, self.entries.values())), most=MOST_STEPS)
        messages = [{"role": "system", "content": rules}, {"role": "user", "content": question}]
        if remarks:
            messages.append({"role": "user", "content": "Your last plan had problems. Write a better one.\n" + "\n".join(remarks)})
        answer = await self.llm.chat(
            model=self.settings.chat_model, messages=messages, format=form(list(self.entries.values())),
            options={"temperature": 0, "num_predict": 600},
        )
        return Plan.model_validate_json(answer.message.content or "")

    async def solve(self, question: str, run_id: str) -> tuple[Plan, dict[str, Any]]:
        """Plan, check, carry out. After a problem, the model may write a new plan, twice at most."""
        remarks: list[str] = []
        for number in range(1, self.settings.plan_tries + 1):
            try:
                plan = await self.write(question, remarks)
                remarks = problems(plan, self.entries)
            except ValidationError as error:
                remarks = [f"this isn't a plan: {error.errors()[0]['msg']}"]
            if not remarks:
                print(f"plan {number}: {len(plan.steps)} steps, checked")
                try:
                    return plan, await carry_out(plan, self.team, self.settings, run_id)
                except StepFailed as error:
                    remarks = [str(error)]
            print(f"plan {number}: " + "; ".join(remarks))
        raise NoPlan("Stopped: no plan that works. Ask in smaller steps, or write the plan yourself.")

    async def sum_up(self, question: str, answers: dict[str, Any]) -> str:
        """The last step: words. The facts stand in the results, not in here."""
        results = fence(json.dumps(answers, ensure_ascii=False, default=str), origin="the plan's results")
        messages = [{"role": "system", "content": WRITER}, {"role": "user", "content": f"{question}\n\n{results}"}]
        answer = await self.llm.chat(model=self.settings.chat_model, messages=messages, options={"temperature": 0, "num_predict": 300})
        return answer.message.content or ""


async def main_async(question: str, file: Path | None) -> str:
    """Do the work and return the last line for the terminal."""
    settings = Settings()
    async with open_catalog(load_servers(comma_list(settings.plan_servers)), settings) as team:
        planner, run_id = Planner(settings, team, get_llm(settings)), str(uuid4())
        if file:  # a person's plan goes through the same check
            plan = Plan.model_validate_json(file.read_text(encoding="utf-8"))
            if found := problems(plan, planner.entries):
                return "This plan won't run:\n  " + "\n  ".join(found)
            try:
                answers = await carry_out(plan, team, settings, run_id)
            except StepFailed as error:
                return str(error)
        else:
            try:
                _, answers = await planner.solve(question, run_id)
            except NoPlan as error:
                return str(error)
        for step, answer in answers.items():
            print(f"{step}: {json.dumps(answer, ensure_ascii=False, default=str)[:300]}")
        return "\n" + await planner.sum_up(question, answers) if question else "done"


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a plan for a question, check it, and carry it out.")
    parser.add_argument("question", nargs="?", default="")
    parser.add_argument("--file", type=Path, help="run the plan in this file instead of asking the model for one")
    args = parser.parse_args()
    if not args.question and not args.file:
        parser.error("give a question or a --file")
    logging.basicConfig(level=logging.ERROR)
    print(anyio.run(main_async, args.question, args.file))
