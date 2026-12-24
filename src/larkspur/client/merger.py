"""larkspur-merger: collects everything for the final question, and says honestly what's missing. It doesn't decide.

Run:  uv run larkspur-merger             all questions from examples/merger/questions.toml
      uv run larkspur-merger --no-model  the same, without the model's own questions and its summary
"""
import argparse
import hashlib
import json
import logging
import re
import tomllib
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

import anyio
from mcp import MCPError
from pydantic import BaseModel, Field, ValidationError

from larkspur.client.catalog import Catalog, load_servers, open_catalog
from larkspur.client.connection import result_text
from larkspur.llm import get_llm
from larkspur.middleware import RUN_ID
from larkspur.security.audit import Logbook
from larkspur.security.context import PURPOSE
from larkspur.security.guards import fence
from larkspur.settings import Settings, comma_list

QUESTIONS = Path("examples/merger/questions.toml")
RUNS = Path("var/merger")  # one folder per run
LIBRARY = "ip-library__search_by_meaning"  # the only door that the model may knock on
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# "Lindholt Springs may end this agreement with 60 days' notice", "Norrvik may leave this agreement at once"
EXIT = re.compile(r"([A-Z]\w+(?: [A-Z]\w+)?) may (?:end|leave) (?:this|the) agreement (?:with (\w+) days|(at once))")
RHYTHM = re.compile(r"every (\w+) minutes")
IN_WORDS = {"ten": 10, "thirty": 30, "sixty": 60, "ninety": 90}
CURIOUS = """You help with a merger. You see what a research library has said so far.
Write up to three short questions about the drug or the pump that are still open. One question, one sentence."""
WRITER = """You write for a deal partner. Say in at most six short sentences what these facts show.
Use only these facts and their numbers. Don't advise, don't decide, and don't work anything out yourself."""


class Question(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    tool: str
    arguments: dict[str, str] = {}


class Finding(BaseModel):
    """One question and how it ended. A no is a finding, too."""

    id: str
    tool: str
    arguments: dict[str, str]
    state: Literal["answered", "denied", "failed", "missing"]
    reason: str = ""
    answer: Any = None
    sha256: str = ""  # the fingerprint of the answer; the same one stands in the logbook


class Fact(BaseModel):
    """Something that code has read or worked out. `sources` says from which answers."""

    name: str
    value: str
    unit: str = ""
    how: str
    sources: list[str]


class More(BaseModel):
    questions: list[str] = Field(max_length=3)


def fingerprint(answer: Any) -> str:
    return hashlib.sha256(json.dumps(answer, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


async def ask(question: Question, team: Catalog, settings: Settings, run_id: str, pause: float = 2) -> Finding:
    """One question. Trouble gets a second try. A no is a no, and nobody asks again."""
    about = question.model_dump()
    server = question.tool.split("__")[0]
    if question.tool not in team.entries:
        return Finding(**about, state="missing", reason=team.missing.get(server, "nobody offers us this tool"))
    entry, reason = team.entries[question.tool], ""
    for attempt in (1, 2):
        try:
            said = await team.clients[server].call_tool(
                entry.tool.name, question.arguments, read_timeout_seconds=settings.tool_timeout_seconds,
                meta={RUN_ID: run_id, PURPOSE: settings.purpose},
            )
        except (MCPError, RuntimeError) as error:  # too slow, or gone
            reason = str(error)
        else:
            if not said.is_error:
                answer = said.structured_content or {"text": result_text(said)}
                return Finding(**about, state="answered", answer=answer, sha256=fingerprint(answer))
            reason = result_text(said).removeprefix(f"Error executing tool {entry.tool.name}: ")
            if not re.search(r"again|is down", reason):  # that's how our servers say that it's only trouble
                return Finding(**about, state="denied", reason=reason)
        if attempt == 1:
            await anyio.sleep(pause)
    return Finding(**about, state="failed", reason=reason)


async def collect(questions: list[Question], team: Catalog, settings: Settings, run_id: str) -> dict[str, Finding]:
    """All servers at the same time, but each one gets its questions one after the other."""
    found: dict[str, Finding] = {}

    async def visit(server: str) -> None:
        for question in questions:
            if question.tool.startswith(f"{server}__"):
                found[question.id] = await ask(question, team, settings, run_id)

    async with anyio.create_task_group() as tasks:
        for server in {question.tool.split("__")[0] for question in questions}:
            tasks.start_soon(visit, server)
    return {question.id: found[question.id] for question in questions}  # in the order of the list


def passages(finding: Finding | None) -> str:
    """The text in an answer, on one line, whether it came as passages, quotes or a whole file."""
    answer = finding.answer if finding and finding.answer else {}
    result = answer.get("result", [])
    if isinstance(result, str):  # a document comes as one long text
        return " ".join(result.split())
    texts = [answer.get("text", "")] + [part.get("text") or part.get("quote") or "" for part in result + answer.get("found", [])]
    return " ".join(" ".join(texts).split())


def about_money(company: str, found: dict[str, Finding]) -> list[Fact]:
    """How a company did over four quarters. We don't mix the two currencies: nobody has given us a rate."""
    facts, rows = [], {}
    for item in ("revenue", "profit", "cash"):
        finding = found.get(f"{company}-{item}")
        if finding and finding.state == "answered":
            rows[item] = [Decimal(str(row["amount"])) for row in finding.answer["result"]]
            unit = f"{finding.answer['result'][0]['currency']} million"
    if "revenue" in rows:
        facts.append(Fact(name=f"{company}: revenue in a year", value=str(sum(rows["revenue"])), unit=unit,
                          how="four quarters added up", sources=[f"{company}-revenue"]))
    if "revenue" in rows and "profit" in rows:
        for when, place in (("first", 0), ("last", -1)):
            margin = (rows["profit"][place] / rows["revenue"][place] * 100).quantize(Decimal("0.1"))
            facts.append(Fact(name=f"{company}: margin in the {when} quarter", value=str(margin), unit="percent",
                              how="operating profit divided by revenue", sources=[f"{company}-revenue", f"{company}-profit"]))
    if "cash" in rows:
        facts.append(Fact(name=f"{company}: change in cash", value=str(rows["cash"][-1] - rows["cash"][0]), unit=unit,
                          how="last quarter minus first quarter", sources=[f"{company}-cash"]))
    return facts


def about_contracts(found: dict[str, Finding]) -> list[Fact]:
    """Who may walk away if Halvenwick is sold, and what only a person can read."""
    facts = []
    for source in ("exits", "corvane", "tessaly"):
        for partner, days, at_once in EXIT.findall(passages(found.get(source))):
            days = "0" if at_once else str(IN_WORDS.get(days, days))
            facts.append(Fact(name=f"may leave: {partner}", value=days, unit="days", how="read in the contract", sources=[source]))
    if (exits := found.get("exits")) and exits.answer:
        for note in exits.answer.get("for_a_person", []):
            if "no text layer" in note:
                facts.append(Fact(name="for a person", value=note.split(":")[0], how="a scan; no program has read it", sources=["exits"]))
    return facts


def work_out(found: dict[str, Finding]) -> list[Fact]:
    """From answers to facts, by code. Where an answer is missing, there's no fact, and no guess."""
    facts = about_money("quillon", found) + about_money("halvenwick", found)
    if (market := found.get("market")) and market.answer:
        facts.append(Fact(name="similar companies: worth", value=str(market.answer["middle"]), unit="times their yearly revenue",
                          how="the median of the peers", sources=["market"]))
    if (recall := found.get("recall")) and recall.answer:
        facts.append(Fact(name="recall: pumps", value=str(recall.answer["pumps_delivered"]), how="all deliveries added up", sources=["recall"]))
        customers = len({row["customer"] for row in recall.answer["deliveries"]})
        facts.append(Fact(name="recall: customers", value=str(customers), how="counted", sources=["recall"]))
    for name, source, document in (("the drug needs a portion every", "need", "qb22"), ("the pump can give one every", "device", "patch-pump")):
        hits = found[source].answer.get("result", []) if source in found and found[source].answer else []
        text = " ".join(" ".join(hit["text"].split()) for hit in hits if document in hit["document"])
        if rhythm := RHYTHM.search(text):
            facts.append(Fact(name=name, value=str(IN_WORDS.get(rhythm[1], rhythm[1])), unit="minutes", how="read in the library", sources=[source]))
    if re.search(r"licence .{0,60}is possible", passages(found.get("licence"))):
        facts.append(Fact(name="licence for the pump", value="possible", how="read in the patent", sources=["licence"]))
    return facts + about_contracts(found)


async def follow_up(found: dict[str, Finding], settings: Settings) -> list[Question]:
    """The model may be curious, but only in the library, and three times at most."""
    seen = " ".join(passages(found.get(name)) for name in ("need", "device", "licence"))
    messages = [{"role": "system", "content": CURIOUS}, {"role": "user", "content": fence(seen[:4000], origin="the library")}]
    try:
        answer = await get_llm(settings).chat(model=settings.chat_model, messages=messages, format=More.model_json_schema(),
                                              options={"temperature": 0, "num_predict": 200})
        wanted = More.model_validate_json(answer.message.content or "").questions
    except (ValidationError, ConnectionError, OSError) as error:
        print(f"  the model has no questions today ({type(error).__name__})")
        return []
    return [Question(id=f"more-{number}", tool=LIBRARY, arguments={"question": text[:300]})
            for number, text in enumerate(wanted, 1) if len(text) >= 3]


async def in_words(facts: list[Fact], settings: Settings) -> str:
    """A few sentences for people in a hurry. A number that isn't in the facts, and the whole text stays out."""
    known = "\n".join(f"{fact.name}: {fact.value} {fact.unit}".strip() for fact in facts)
    messages = [{"role": "system", "content": WRITER}, {"role": "user", "content": fence(known, origin="our facts")}]
    try:
        answer = await get_llm(settings).chat(model=settings.chat_model, messages=messages, options={"temperature": 0, "num_predict": 300})
    except (ConnectionError, OSError) as error:
        return f"(No summary: the model can't be reached, {type(error).__name__}.)"
    text = (answer.message.content or "").strip()
    if invented := set(NUMBER.findall(text)) - set(NUMBER.findall(known)):
        return f"(No summary: the model wrote a number that isn't ours: {', '.join(sorted(invented))}.)"
    return text


async def main_async(model: bool) -> None:
    settings, run_id = Settings(purpose="valuation"), str(uuid4())
    questions = [Question(**one) for one in tomllib.loads(QUESTIONS.read_text(encoding="utf-8"))["question"]]
    book = Logbook(settings.audit_dir, "merger-local")
    await book.write({"event": "start", "run_id": run_id, "what": f"the final question, {len(questions)} questions from {QUESTIONS.name}"})
    async with open_catalog(load_servers(comma_list(settings.merger_servers)), settings) as team:
        print(f"{len(team.clients)} servers are here, {len(team.missing)} missing")
        found = await collect(questions, team, settings, run_id)
        if model:
            found |= await collect(await follow_up(found, settings), team, settings, run_id)
    for finding in found.values():
        await book.write({"event": "finding", "run_id": run_id, "what": finding.id, "answer": finding.state, "sha256": finding.sha256})
    facts = work_out(found)
    summary = await in_words(facts, settings) if model else ""

    folder = RUNS / run_id
    folder.mkdir(parents=True)
    page = {"run_id": run_id, "at": datetime.now(UTC).isoformat(timespec="seconds"),
            "findings": [finding.model_dump() for finding in found.values()], "facts": [fact.model_dump() for fact in facts], "summary": summary}
    (folder / "findings.json").write_text(json.dumps(page, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for finding in found.values():
        print(f"  {finding.state:<9} {finding.id:<19} {finding.reason or finding.tool}"[:150])
    print(f"\n{len(facts)} facts:")
    for fact in facts:
        print(f"  {fact.name:<42} {fact.value} {fact.unit}".rstrip())
    if summary:
        print(f"\nIn a model's words:\n{summary}")
    print(f"\n{folder}/findings.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect everything for the final question.")
    parser.add_argument("--no-model", action="store_true", help="only the questions from the list, and only facts")
    args = parser.parse_args()
    logging.basicConfig(level=logging.ERROR)
    anyio.run(main_async, not args.no_model)


if __name__ == "__main__":
    main()
