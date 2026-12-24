"""The footnotes for the final question: for every fact, the way back to the logbooks. One gap, and there's no page.

Run from the project folder:
  uv run python scripts/evidence.py                 the newest run of larkspur-merger
  uv run python scripts/evidence.py --run <run_id>  a certain one
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any

from larkspur.client.merger import RUNS, Fact, Finding, fingerprint, work_out
from larkspur.security.audit import read_book
from larkspur.settings import Settings

FOLDER = Path("compliance/strategy")


def lines_of(run_id: str, books: Path) -> dict[str, list[dict[str, Any]]]:
    """Every line of this run, from all books. read_book() stops at the first line that somebody has changed."""
    return {path.stem: [line for line in read_book(path) if line.get("run_id") == run_id] for path in sorted(books.glob("*.jsonl"))}


def proof(finding: Finding, books: dict[str, list[dict[str, Any]]], used: set[str]) -> dict[str, Any]:
    """Two witnesses for one answer: the analyst's own book, and the book of the server that has answered.

    Each line may be a witness only once. A server gets its questions one after the other, so its lines stand in the same order.
    """
    server, tool = finding.tool.split("__")
    ours = [line for line in books.get("merger-local", []) if line["event"] == "finding" and line["what"] == finding.id]
    theirs = [line for name in (server, f"{server}-local") for line in books.get(name, [])
              if line["event"] == "decision" and line["tool"] == tool and line["arguments"] == sorted(finding.arguments)]
    if not ours or ours[-1]["sha256"] != finding.sha256 or ours[-1]["answer"] != finding.state:
        raise LookupError(f"{finding.id}: our own logbook tells it differently")
    if finding.answer is not None and fingerprint(finding.answer) != finding.sha256:
        raise LookupError(f"{finding.id}: the answer has been changed after the run")
    place = None
    if finding.state in ("answered", "denied"):
        free = [line for line in theirs if line["hash"] not in used]
        place = next((line for line in free if line["allow"] == (finding.state == "answered")), None)
        if place is None and finding.state == "denied" and not finding.reason.startswith("Turned away"):
            place = next(iter(free), None)  # "there's no such file" is a no, too, but the judge has said yes first
        if place is None:
            raise LookupError(f"{finding.id}: the server {server} knows nothing about it")
        used.add(place["hash"])
    return {"question": finding.id, "tool": finding.tool, "state": finding.state, "reason": finding.reason, "answer_sha256": finding.sha256,
            "our_line": ours[-1]["seq"], "our_hash": ours[-1]["hash"],
            "server_line": place["seq"] if place else None, "server_hash": place["hash"] if place else None}


def footnotes(page: dict[str, Any], books: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """The whole chain: fact, answer, two lines in two books. Raises LookupError at the first gap."""
    findings = {one["id"]: Finding(**one) for one in page["findings"]}
    facts = [Fact(**one) for one in page["facts"]]
    again = work_out(findings)  # nobody has to believe a number: we work it out once more
    for fact in facts:
        if fact not in again:
            raise LookupError(f"{fact.name}: {fact.value} doesn't follow from the answers")
    used: set[str] = set()
    proofs = {name: proof(finding, books, used) for name, finding in findings.items()}
    return {
        "run_id": page["run_id"],
        "facts": [fact.model_dump() for fact in facts],
        "proofs": list(proofs.values()),
        "books": {name: {"seq": lines[-1]["seq"], "hash": lines[-1]["hash"]} for name, lines in books.items() if lines},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prove every fact of a run with lines from the logbooks.")
    parser.add_argument("--run", default="")
    wanted = parser.parse_args().run
    pages = sorted(RUNS.glob("*/findings.json"), key=lambda path: path.stat().st_mtime)
    pages = [path for path in pages if wanted in ("", path.parent.name)]
    if not pages:
        sys.exit("There is no such run. First: uv run larkspur-merger")
    page = json.loads(pages[-1].read_text(encoding="utf-8"))
    try:
        notes = footnotes(page, lines_of(page["run_id"], Settings().audit_dir))
    except (LookupError, ValueError) as error:
        sys.exit(f"NO PROOF: {error}")
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / "evidence.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    where = {one["question"]: one for one in notes["proofs"]}
    for fact in notes["facts"]:
        lines = ", ".join(f"{where[name]['tool'].split('__')[0]} line {where[name]['server_line']}" for name in fact["sources"])
        print(f"  {fact['name']:<42} {fact['value'] + ' ' + fact['unit']:<18}  {lines}"[:140].rstrip())
    states = [one["state"] for one in notes["proofs"]]
    print(f"\n{len(notes['facts'])} facts, all proven. {len(states)} questions: " + ", ".join(f"{states.count(state)} {state}" for state in sorted(set(states))))
    print(f"{FOLDER}/evidence.json")


if __name__ == "__main__":
    main()
