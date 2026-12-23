"""larkspur-analyst: a recalled batch, from the first question to the letter that waits for your yes.

Run:  uv run larkspur-analyst HV-0417            [--ring] tells the deal desk when the report is ready
"""
import argparse
import json
import logging
import re
from collections import Counter
from pathlib import Path
from typing import Any
from uuid import uuid4

import anyio
from mcp import MCPError
from mcp.server.mcpserver import AcceptedElicitation, DeclinedElicitation
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ElicitRequestFormParams
from pydantic import BaseModel, Field

from larkspur.client.catalog import Catalog, load_servers, open_catalog
from larkspur.client.person import ask_for
from larkspur.client.planner import Plan, Step, StepFailed, take_step
from larkspur.llm import get_llm
from larkspur.middleware import RUN_ID
from larkspur.security.approval import Approval, Outbox
from larkspur.security.audit import Logbook
from larkspur.security.context import PURPOSE
from larkspur.security.guards import fence
from larkspur.security.labels import Labels
from larkspur.security.webhooks import ring
from larkspur.settings import Settings, comma_list

PLAN = Path("examples/plans/supply-recall.json")
QUILLON_PRODUCTS = {"QB-17"}  # the other company's; what we find out about them stays with us
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
WRITER = """You help an analyst with a recall. Write three short questions for the supplier, one per line.
Ask about the fault, about new parts and about who pays. Use only the facts you get. No introduction."""


class Findings(BaseModel):
    """What we know, put together by code. `missing` says what we don't know, and why."""

    batch: str
    part: str = ""
    supplier: str = ""
    status: str = ""
    pumps: int = 0
    customers: dict[str, int] = Field(default_factory=dict)
    others_behind_it: list[str] | None = None  # None: we don't know. An empty list: we know that there's nobody
    also_behind_quillon: list[str] | None = None
    clause: str = ""
    missing: dict[str, str] = Field(default_factory=dict)


async def behind_quillon(found: Findings, chains: list[str], team: Catalog, settings: Settings, run_id: str) -> list[str] | None:
    """Which of these suppliers also stand behind a product of Quillon? None means: we couldn't find out."""
    hit = []
    for name in [found.supplier, *found.others_behind_it]:
        if name != found.supplier:  # the plan can't know these names, so these steps come on top
            step = Step(id="s5", tool="graph__what_depends_on", arguments={"name": name}, why="is Quillon hit, too?")
            try:
                chains = (await take_step(step, {}, team, settings, run_id))["result"]
            except StepFailed as error:
                found.missing[f"{step.tool} {name}"] = str(error).split(": ")[-1]
                return None
        if any(product in line.split(" → ") for line in chains for product in QUILLON_PRODUCTS):
            hit.append(name)
    return hit


async def look_around(batch: str, team: Catalog, settings: Settings, run_id: str) -> Findings:
    """Carry out the saved plan. A step that fails leaves a gap in the report, and the others go on."""
    plan = Plan.model_validate_json(PLAN.read_text(encoding="utf-8").replace("$batch", batch))
    answers: dict[str, Any] = {}
    found = Findings(batch=batch)
    for step in plan.steps:
        if "s1" in answers:  # the contract's name comes from the supplier's name, and code puts it together
            contract = "halvenwick/contracts/" + answers["s1"]["supplier"].lower().replace(" ", "-") + "-supply.txt"
            step.arguments = {name: value.replace("$contract", contract) for name, value in step.arguments.items()}
        elif step.id != "s1":
            found.missing[step.tool] = "it needs the batch report"
            continue
        if step.tool not in team.entries:
            found.missing[step.tool] = "this server isn't on the team today"
            continue
        try:
            answers[step.id] = await take_step(step, answers, team, settings, run_id)
        except StepFailed as error:
            found.missing[step.tool] = str(error).split(": ")[-1]
    if report := answers.get("s1"):
        sent = Counter()
        for delivery in report["deliveries"]:
            sent[delivery["customer"]] += delivery["pumps"]
        found = found.model_copy(update={key: report[key] for key in ("part", "supplier", "status")})
        found.customers, found.pumps = dict(sent), report["pumps_delivered"]
    if "s2" in answers:
        found.others_behind_it = sorted({line.split(" → ")[0] for line in answers["s2"]["result"]} - {found.supplier})
    if "s2" in answers and "s3" in answers:
        found.also_behind_quillon = await behind_quillon(found, answers["s3"]["result"], team, settings, run_id)
    if contract := answers.get("s4"):
        clause = re.search(r"^\d+\. Faulty goods\n(.+?)\n\n", contract["text"], re.MULTILINE | re.DOTALL)
        found.clause = " ".join(clause[1].split()) if clause else ""
        if not clause:
            found.missing["contract"] = "there is no section about faulty goods"
    return found


async def questions(found: Findings, settings: Settings) -> str:
    """Three questions, in a model's words. They go into the letter, so it gets only facts that may be in the letter."""
    facts = found.model_dump_json(exclude={"missing", "others_behind_it", "also_behind_quillon"})
    messages = [{"role": "system", "content": WRITER}, {"role": "user", "content": fence(facts, origin="our findings")}]
    try:
        answer = await get_llm(settings).chat(
            model=settings.chat_model, messages=messages, options={"temperature": 0, "num_predict": 250}
        )
    except Exception as error:  # no model today: the facts are fine without it
        found.missing["questions"] = f"the model can't be reached ({type(error).__name__})"
        return ""
    text = (answer.message.content or "").strip()
    if invented := set(NUMBER.findall(text)) - set(NUMBER.findall(facts)) - {"1", "2", "3"}:
        found.missing["questions"] = f"left out: the model wrote a number that isn't ours ({', '.join(sorted(invented))})"
        return ""
    if any(name.lower() in text.lower() for name in ["Quillon", *(found.others_behind_it or [])]):
        found.missing["questions"] = "left out: the model wrote a name that Halvenwick shouldn't read"
        return ""
    return text


def letter(found: Findings, text: str) -> str:
    """For Halvenwick. Only their own facts: nothing about Quillon, and nothing about what we think."""
    lines = [f"# Recall of batch {found.batch}", "", f"Part: {found.part}, from {found.supplier}. Status: {found.status}.", ""]
    lines += [f"- {customer}: {pumps} pumps" for customer, pumps in found.customers.items()]
    lines += ["", f"Together: {found.pumps} pumps. Please confirm these numbers.", ""]
    return "\n".join(lines + (["## Questions that we suggest for the supplier", "", text, ""] if text else []))


def report(found: Findings, text: str, run_id: str) -> str:
    """For us: every fact with its source, and every gap with its reason."""
    behind, quillon = (
        "unknown" if names is None else ", ".join(names) or "nobody"
        for names in (found.others_behind_it, found.also_behind_quillon)
    )
    lines = [
        f"# Recall report {found.batch} (internal)", "", f"Run: {run_id}", "", "| What | Fact | Source |", "|---|---|---|",
        f"| Part and supplier | {found.part}, {found.supplier} | finance |", f"| Status | {found.status} | finance |",
        *[f"| {customer} | {pumps} pumps | finance |" for customer, pumps in found.customers.items()],
        f"| Together | {found.pumps} pumps | finance, added up by code |", f"| Also behind this part | {behind} | graph |",
        f"| Also behind Quillon's product | {quillon} | graph |",
        f"| Who pays | {found.clause or 'unknown'} | contract, section 3 |", "", "## Not known", "",
        *([f"- {what}: {why}" for what, why in found.missing.items()] or ["- nothing is missing"]), "",
    ]
    return "\n".join(lines + (["## Questions for the supplier (written by a model)", "", text, ""] if text else []))


async def send_with_a_yes(name: str, settings: Settings, book: Logbook, run_id: str) -> str:
    """The one step that can't be undone. The same question as in Lab 66, and a yes counts only for what was shown."""
    outbox = Outbox(settings.reports_dir, settings.outbox_dir, Labels(settings.policies_dir))
    try:
        _, shown, _ = outbox.prepare(name, "halvenwick")
        question = await outbox.ask(name, "halvenwick")
        form = ElicitRequestFormParams(message=question.message, requested_schema=Approval.model_json_schema())
        said = await ask_for("analyst")(None, form)
        yes = said.action == "accept"
        await book.write({"event": "approval", "run_id": run_id, "what": question.message, "answer": said.action})
        if yes and outbox.prepare(name, "halvenwick")[1] != shown:
            return "not sent: the letter has changed since you were asked"
        answer = AcceptedElicitation(data=Approval(approve=True)) if yes else DeclinedElicitation()
        return outbox.send(name, "halvenwick", answer, "analyst")
    except ToolError as error:
        return str(error)


async def notebook(team: Catalog, tool: str, arguments: dict, settings: Settings, meta: dict) -> tuple[str, bool]:
    """The memory is a help, not a must. If it's away, the analyst goes on without it."""
    try:
        return await team.call(tool, arguments, settings.tool_timeout_seconds, meta)
    except (MCPError, RuntimeError) as error:
        return str(error), False


async def main_async(batch: str, bell: bool) -> str:
    settings, run_id = Settings(purpose="recall-check"), str(uuid4())
    book, topic, meta = Logbook(settings.audit_dir, "analyst-local"), f"recall-{batch.lower()}", {RUN_ID: run_id, PURPOSE: "recall-check"}
    await book.write({"event": "start", "run_id": run_id, "what": f"recall of {batch}, plan {PLAN.name}"})
    async with open_catalog(load_servers(comma_list(settings.analyst_servers)), settings) as team:
        for name, reason in team.missing.items():
            print(f"  not there: {name} ({reason})")
        remembers = "memory" in team.clients
        if remembers:
            text, known = await notebook(team, "memory__recall", {"topic": topic}, settings, meta)
            print(f"  from last time: {json.loads(text)['text']}" if known else "  from last time: nothing")
        found = await look_around(batch, team, settings, run_id)
        if not found.customers:
            return f"No report: {'; '.join(dict.fromkeys(found.missing.values())) or 'nobody has received this batch'}"
        text = await questions(found, settings)
        settings.reports_dir.mkdir(parents=True, exist_ok=True)
        ours = settings.reports_dir / f"{topic}.md"
        ours.write_text(report(found, text, run_id), encoding="utf-8")
        (settings.reports_dir / f"letter-{topic}.md").write_text(letter(found, text), encoding="utf-8")
        if remembers:
            fact = f"{len(found.customers)} customers, {found.pumps} pumps, gaps in the report: {len(found.missing)}"
            said, saved = await notebook(team, "memory__remember", {"topic": topic, "text": fact}, settings, meta)
            if not saved:
                print(f"  not remembered: {said}")
    print(f"\n{ours.read_text(encoding='utf-8')}")
    if bell:
        rang = await ring(settings, "deal-desk", "recall.ready", {"run_id": run_id})
        print("  the deal desk knows" if rang else "  nobody opened at the deal desk")
    ending = await send_with_a_yes(f"letter-{topic}", settings, book, run_id)
    await book.write({"event": "end", "run_id": run_id, "what": ending})
    return f"  {ending}\n  everything about this run: uv run python scripts/audit.py show --run {run_id}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Work out a recall: who is affected, who pays, what to ask.")
    parser.add_argument("batch")
    parser.add_argument("--ring", action="store_true", help="tell the deal desk when the report is ready")
    args = parser.parse_args()
    if not re.fullmatch(r"HV-\d{4}", args.batch):
        parser.error("a batch looks like HV-0417")
    logging.basicConfig(level=logging.ERROR)
    print(anyio.run(main_async, args.batch, args.ring))
