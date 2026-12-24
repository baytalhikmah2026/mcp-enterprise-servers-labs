"""From facts to an answer, by rules that people have written. Every line of the answer says which facts it stands on.

Run from the project folder, after scripts/evidence.py:
  uv run python scripts/decide.py                   show the answer
  uv run python scripts/decide.py --write           also write the memo: deal-log/10-closing.md
  uv run python scripts/decide.py --rules my.toml   the same facts, other rules
"""
import argparse
import json
import re
import tomllib
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

EVIDENCE = Path("compliance/strategy/evidence.json")
RULES = Path("examples/merger/rules.toml")
MEMO = Path("deal-log/10-closing.md")
ANSWERS = {
    "merge": "Yes, they should merge.",
    "conditions": "Yes, but on conditions; and if they aren't met by {day}, take the licence for the patch pump instead.",
    "conditions, no plan B": "Yes, but on conditions; and if they aren't met by {day}, no.",
    "licence": "No merger. Take the licence for the patch pump instead.",
    "no": "No.",
}


@dataclass
class Answer:
    verdict: str
    why: list[str] = field(default_factory=list)
    conditions: list[str] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)


def decide(notes: dict[str, Any], rules: dict[str, Any]) -> Answer:
    facts = {fact["name"]: fact["value"] for fact in notes["facts"]}
    leaving = {name.removeprefix("may leave: "): int(days) for name, days in facts.items() if name.startswith("may leave: ")}
    to_read = [fact["value"] for fact in notes["facts"] if fact["name"] == "for a person"]
    no_answer = [one for one in notes["proofs"] if one["state"] != "answered"]
    pumps, licence = facts.get("recall: pumps"), facts.get("licence for the pump") == "possible"
    need, gives = facts.get("the drug needs a portion every"), facts.get("the pump can give one every")
    fits = bool(need and gives and int(gives) <= int(need))
    margins = {name: facts.get(f"{name}: margin in the last quarter") for name in ("quillon", "halvenwick")}

    answer = Answer("merge")
    answer.unknown = [f"{one['question']}: {one['state']}, {one['reason']}" for one in no_answer]
    answer.unknown += [f"{place}: a scan, a person has to read it" for place in to_read]

    # 1. The red lines. Nothing makes up for one of these.
    lines, broken = rules["red_lines"], []
    if len(no_answer) > lines["max_open_questions"]:
        broken.append(f"{len(no_answer)} question{'s' * (len(no_answer) != 1)} without an answer, and more than {lines['max_open_questions']} is guessing")
    if pumps and int(pumps) > lines["max_recall_pumps"]:
        broken.append(f"the recall has {pumps} pumps")
    for name, margin in margins.items():  # what nobody could tell us isn't a zero. It's a hole, and we call it one
        if margin is None:
            broken.append(f"nobody could tell us the margin of {name}")
        elif Decimal(margin) < Decimal(str(rules["health"]["min_margin"])):
            broken.append(f"{name} has a margin of only {margin} percent")
    if rules["reason"]["fit_required"] and not fits:
        broken.append("nothing shows that the drug and the pump belong together")
    if broken:
        return Answer("licence" if licence and fits else "no", broken, [], answer.unknown)

    # 2. The reason to do it.
    if fits:
        answer.why.append(f"QB-22 needs a portion every {need} minutes. The patch pump can give one every {gives}, and Quillon builds no such device.")
    answer.why += [f"{name.capitalize()} earns {margin} percent of its revenue." for name, margin in margins.items()]

    # 3. What has to happen first.
    wanted = rules["conditions"]
    if wanted["partners_may_leave"] and leaving:
        who = ", ".join(f"{name} ({f'{days} days' if days else 'at once'})" for name, days in sorted(leaving.items()))
        answer.conditions.append(f"Everybody who may leave after a sale agrees in writing to stay: {who}.")
    if pumps is None:
        answer.conditions.append("Somebody finds out how many pumps the recall has. We couldn't.")
    elif int(pumps) > wanted["recall_reserve_above"]:
        answer.conditions.append(f"Halvenwick puts money aside for the recall: {pumps} pumps at {facts['recall: customers']} customers.")
    cash = facts.get("quillon: change in cash")
    if wanted["explain_falling_cash"] and cash is None:
        answer.conditions.append("Somebody finds out how Quillon's cash has changed. We couldn't.")
    elif wanted["explain_falling_cash"] and Decimal(cash) < 0:
        answer.conditions.append(f"Quillon explains why its cash has fallen by EUR {-Decimal(cash)} million while it shows a profit.")
    for one in no_answer:
        answer.conditions.append(f"Somebody who may do it answers the open question \"{one['question']}\" before the boards vote.")
    answer.conditions += [f"A person reads the scan {place}." for place in to_read]
    if answer.conditions:
        answer.verdict = "conditions" if licence else "conditions, no plan B"
    return answer


def memo(answer: Answer, notes: dict[str, Any], rules: dict[str, Any], before: str = "") -> str:
    """The last page of the deal log. Code writes the numbers. Your name and your own words stay as they were on the page before."""
    name = re.search(r"^\*\*From:\*\* (.+)$", before, re.MULTILINE)
    words = re.search(r"^## In my own words\n\n(.+?)\n\n## ", before, re.MULTILINE | re.DOTALL)
    where = {one["question"]: one for one in notes["proofs"]}
    rows = [f"| {fact['name']} | {fact['value']} {fact['unit']} | " + ", ".join(
        f"{where[name]['tool'].split('__')[0]}, line {where[name]['server_line']}" for name in fact["sources"]) + " |" for fact in notes["facts"]]
    return "\n".join([
        "# Project Larkspur: the answer", "",
        f"**From:** {name[1] if name else '(your name), AI platform engineer'}", "**To:** Maren Achterberg, deal partner; Tobias Reyes, clean-team counsel, Orrinmoor Advisory",
        f"**For the vote on:** {rules['dates']['boards_vote']}", "",
        "## Should they merge, and on what terms?", "", f"**{ANSWERS[answer.verdict].format(day=rules['dates']['earliest_merger'])}**", "",
        "## Why", "", *[f"- {line}" for line in answer.why], "",
        "## Conditions", "", *([f"{number}. {line}" for number, line in enumerate(answer.conditions, 1)] or ["None."]), "",
        "## What we don't know", "", *([f"- {line}" for line in answer.unknown] or ["- Every question has an answer."]), "",
        "## In my own words", "", words[1] if words else "(your three sentences for Maren)", "",
        "## Every number, and where it stands", "", "| Fact | Value | Logbook |", "|---|---|---|", *rows, "",
        f"Run `{notes['run_id']}`. The proofs are in `{EVIDENCE.as_posix()}`, and the logbooks are sealed.", "",
        "A person decides. This page only shows what follows from the facts and from the rules in `examples/merger/rules.toml`.", "",
        "All companies, people and numbers are made up for a training course.", "",
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the rules to the proven facts.")
    parser.add_argument("--rules", type=Path, default=RULES)
    parser.add_argument("--write", action="store_true", help="write the memo")
    args = parser.parse_args()
    if not EVIDENCE.exists():
        raise SystemExit("There are no proven facts yet. First: uv run python scripts/evidence.py")
    notes, rules = json.loads(EVIDENCE.read_text(encoding="utf-8")), tomllib.loads(args.rules.read_text(encoding="utf-8"))
    answer = decide(notes, rules)
    print(ANSWERS[answer.verdict].format(day=rules["dates"]["earliest_merger"]))
    for title, lines in (("Why", answer.why), ("Conditions", answer.conditions), ("What we don't know", answer.unknown)):
        if lines:
            print(f"\n{title}:\n" + "\n".join(f"  - {line}" for line in lines))
    if args.write:
        before = MEMO.read_text(encoding="utf-8") if MEMO.exists() else ""
        MEMO.write_text(memo(answer, notes, rules, before), encoding="utf-8")
        print(f"\nWritten: {MEMO}")


if __name__ == "__main__":
    main()
