"""The day of the audit: every trick on the burglars' list, one after the other, and one page with the results.

Run from the project folder:
  uv run python scripts/audit_day.py            only what works without the building (about a minute)
  uv run python scripts/audit_day.py --open     the attacks on the front door, too: after scripts/open_up.sh and scripts/redteam.sh
"""
import sys
import tomllib
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

RISKS = tomllib.loads(Path("compliance/risks.toml").read_text(encoding="utf-8"))["risks"]
NOTES, PAGE = Path("reports/audit.xml"), Path("reports/audit.md")


def attempts(notes: Path) -> dict[str, str]:
    """Every attack with its result: "stopped", "GOT IN" or "not tried"."""
    found = {}
    for case in ET.parse(notes).iter("testcase"):
        name = f"{case.get('classname').replace('.', '/')}.py::{case.get('name')}"
        bad = case.find("failure") is not None or case.find("error") is not None
        found[name] = "GOT IN" if bad else "not tried" if case.find("skipped") is not None else "stopped"
    return found


def results(risk: dict, found: dict[str, str]) -> Counter:
    """What has become of the attacks for this risk. An attack that isn't in the notes hasn't been tried."""
    count = Counter()
    for wanted in risk["tests"]:
        hits = [result for name, result in found.items() if name.split("[")[0] == wanted or name.startswith(wanted + "::")]
        count.update(hits or ["not tried"])
    return count


def main() -> None:
    building = "--open" in sys.argv
    wanted = sorted({test for risk in RISKS for test in risk["tests"] if building or "redteam" not in test})
    NOTES.parent.mkdir(exist_ok=True)
    NOTES.unlink(missing_ok=True)  # notes from yesterday say nothing about today
    marks = "not services" if building else "not services and not redteam"
    pytest.main(["-q", "--no-header", "--tb=line", "-m", marks, f"--junitxml={NOTES}", *wanted])

    found = attempts(NOTES)
    lines = [f"# Audit of {date.today()}", "", "| Risk | Also known as | Tried | Got in | Not tried | What stays open |", "|---|---|---|---|---|---|"]
    print(f"\n{'':<7}{'risk':<36}{'tried':>5}{'got in':>8}{'not tried':>11}")
    got_in = missing = 0
    for risk in RISKS:
        count = results(risk, found)
        tried = count["stopped"] + count["GOT IN"]
        got_in += count["GOT IN"]
        missing += count["not tried"]
        print(f"{risk['id']:<7}{risk['name']:<36}{tried:>5}{count['GOT IN']:>8}{count['not tried']:>11}")
        cells = [f"{risk['id']} {risk['name']}", risk["also"], tried, count["GOT IN"], count["not tried"], risk["gap"]]
        lines.append(f"| {' | '.join(map(str, cells))} |")
    PAGE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nThe page for Tobias, with the open points: {PAGE}")
    sys.exit(1 if got_in or (building and missing) else 0)  # an attack that nobody has tried isn't a good result


if __name__ == "__main__":
    main()
