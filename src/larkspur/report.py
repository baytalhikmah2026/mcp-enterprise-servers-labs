"""The evidence report: what we can show for each rule, counted by code. It never says "compliant". People say that.

Run:  uv run larkspur-report dora     (or ai-act, or gdpr)
"""
import argparse
import json
import sys
import tomllib
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from jinja2 import Environment, PackageLoader, StrictUndefined
from pydantic import BaseModel, ConfigDict, Field

from larkspur.compliance import Facts, look_at_the_books, paused, register
from larkspur.settings import Settings

Framework = Literal["dora", "ai-act", "gdpr"]
NAMES = {"dora": "DORA", "ai-act": "EU AI Act", "gdpr": "GDPR"}
Status = Literal["evidence found", "no evidence", "needs a person"]


class Control(BaseModel):
    """One question, where it comes from, and the function that looks for facts."""

    model_config = ConfigDict(extra="forbid")  # a typing slip in the table is an error, not a missing rule
    question: str
    evidence: str
    dora: str = ""
    ai_act: str = Field(default="", alias="ai-act")
    gdpr: str = ""

    def article(self, framework: Framework) -> str:
        return {"dora": self.dora, "ai-act": self.ai_act, "gdpr": self.gdpr}[framework]


class Finding(BaseModel):
    question: str
    article: str
    status: Status
    facts: str


class Report(BaseModel):
    framework: str
    written: str
    first_line: str = Field(description="when the logbooks begin")
    decisions: int = Field(description="how many decisions the logbooks hold")
    findings: list[Finding]


class BooksNotInOrder(Exception):
    """A logbook doesn't fit together. Then there is no report, because every number in it would be a guess."""


type Answer = tuple[Status, str]


def who_called(facts: Facts, settings: Settings) -> Answer:
    if not facts.decisions:
        return "no evidence", "The logbooks are empty."
    text = f"{facts.decisions} decisions are in the logbooks. {facts.nameless} of them have no caller's name."
    return ("needs a person", f"{text} Who was that?") if facts.nameless else ("evidence found", text)


def least_privilege(facts: Facts, settings: Settings) -> Answer:
    cases = json.loads((settings.policies_dir / "cases_test.json").read_text(encoding="utf-8"))["cases"]
    noes = sum(not case["allow"] for case in cases)
    text = f"{len(cases)} example cases are tested before new rules reach the judge; {noes} of them have to end with a no."
    return "evidence found", f"{text} In real use, {facts.refused} of {facts.decisions} requests were refused."


def sealed_records(facts: Facts, settings: Settings) -> Answer:
    if not facts.books:
        return "no evidence", "There are no logbooks yet."
    lines, open_books = sum(book.lines for book in facts.books), [book.name for book in facts.books if not book.sealed]
    text = f"{lines} lines in {len(facts.books)} books fit together."
    if open_books:
        return "no evidence", f"{text} Never sealed so far: {', '.join(open_books)}."
    oldest = min(book.sealed for book in facts.books)
    age = (date.today() - date.fromisoformat(oldest[:10])).days
    if age > 7:
        return "needs a person", f"{text} The oldest seal is {age} days old. Who seals them every week?"
    return "evidence found", f"{text} Every book was sealed within the last week."


def covered_people(facts: Facts, settings: Settings) -> Answer:
    seen = facts.people
    text = f"The rule for names was: hide in {seen['hide']} requests, half cover in {seen['mask']}, show in {seen['show']}."
    return ("needs a person", f"{text} Was each open one needed?") if seen["show"] else ("evidence found", text)


def known_uses(facts: Facts, settings: Settings) -> Answer:
    uses = register(settings.compliance_dir).uses
    wrong = [use.name for use in uses if use.allowed and use.kind != "not on the list"]
    if wrong:
        return "needs a person", f"Switched on, although a lawyer hasn't agreed: {'; '.join(wrong)}."
    running = sum(use.allowed for use in uses)
    return "evidence found", f"{len(uses)} uses are written down, {running} of them are allowed, and each has a person in charge."


def stop_button(facts: Facts, settings: Settings) -> Answer:
    state = f"It is stopped right now: {paused(settings)}." if paused(settings) else "The button exists, and the assistant is working."
    return "needs a person", f"{state} When did somebody last try it?"


def erasures(facts: Facts, settings: Settings) -> Answer:
    from larkspur.erasure import receipts  # only here: it brings all the stores along

    signed = receipts(settings.compliance_dir)
    if not signed:
        return "needs a person", "The way to do it is tested. Nobody has asked for it so far. Is that right?"
    unread = [path for receipt in signed for path in receipt["to_read"]]
    text = f"Signed receipts: {len(signed)}."
    return ("needs a person", f"{text} Please confirm that these were cleaned by hand: {', '.join(unread)}.") if unread else (
        "evidence found", text)


def fences(facts: Facts, settings: Settings) -> Answer:
    table = json.loads((settings.policies_dir / "data.json").read_text(encoding="utf-8"))["labels"]
    fenced = [place for place, label in table.items() if "region" in label]
    refused = sum(number for reason, number in facts.reasons.items() if "has to stay in the region" in reason)
    if not fenced:
        return "no evidence", "No data has a region."
    text = f"Places with a fence: {len(fenced)}. Requests from outside that were refused: {refused}."
    return "needs a person", f"{text} Which contracts cover people who travel?"


LOOK = {look.__name__: look for look in (
    who_called, least_privilege, sealed_records, covered_people, known_uses, stop_button, erasures, fences
)}


def controls(folder: Path) -> list[Control]:
    found = tomllib.loads((folder / "controls.toml").read_text(encoding="utf-8"))["controls"]
    return [Control(**one) for one in found]


def write_report(framework: Framework, settings: Settings) -> Report:
    facts = look_at_the_books(settings)
    if problems := [f"{book.name}: {book.problem}" for book in facts.books if book.problem]:
        raise BooksNotInOrder("; ".join(problems))
    findings = []
    for control in controls(settings.compliance_dir):
        if article := control.article(framework):
            status, text = LOOK[control.evidence](facts, settings)
            findings.append(Finding(question=control.question, article=article, status=status, facts=text))
    now = datetime.now(UTC).isoformat(timespec="minutes")
    return Report(
        framework=NAMES[framework], written=now, first_line=facts.first, decisions=facts.decisions, findings=findings
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the evidence report for one law into reports/.")
    parser.add_argument("framework", choices=NAMES)
    framework = parser.parse_args().framework
    try:
        report = write_report(framework, Settings())
    except BooksNotInOrder as error:
        sys.exit(f"No report. First, somebody has to look at the logbooks: {error}")
    pages = Environment(loader=PackageLoader("larkspur"), undefined=StrictUndefined, trim_blocks=True)  # Markdown, not HTML
    path = Path("reports") / f"evidence-{framework}-{report.written[:10]}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(pages.get_template("evidence.md").render(report=report) + "\n", encoding="utf-8")
    for finding in report.findings:
        print(f"{finding.status:<15} {finding.question}")
    print(f"\nWritten: {path.as_posix()}")
