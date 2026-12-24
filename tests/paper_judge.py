"""A judge made of paper: the rules of Labs 42 and 43 in Python, so that everyday tests don't need OPA.

policies/cases_test.json keeps the two judges together: both have to answer every case in it in the same way.
"""
import json
from pathlib import Path

from larkspur.security.attestation import NotProven, check


def judge(question: dict, folder: Path = Path("policies")) -> dict:
    """The same answer that policies/access.rego gives."""
    table = json.loads((folder / "data.json").read_text(encoding="utf-8"))
    who, reasons = question["subject"], []
    if paused := json.loads((folder / "pause.json").read_text(encoding="utf-8"))["paused"]:
        reasons.append(f"the assistant is stopped: {paused}")
    roles = set(who["roles"]) & set(table["groups"]["everyone"])
    tools = {tool for tool, group in table["tools"].items() if roles & set(table["groups"][group])}
    cleared = not who["purpose"] or who["purpose"] in who["cleared_for"]

    located = who["region"] in ("eu", "us", "other", "inside")

    home = question.get("environment", {}).get("home", "")

    def region_fits(label: dict) -> bool:
        return "region" not in label or (home == label["region"] and who["region"] in (label["region"], "inside"))

    def attested() -> bool:
        proof, key = question.get("environment", {}).get("attestation", ""), json.loads((folder / "attestation.json").read_text())
        try:
            return bool(check(proof, key["attestation"]["key"], who.get("client_id", "")))
        except (NotProven, ValueError):
            return False

    def seal_fits(label: dict) -> bool:
        return not label.get("sealed") or attested()

    def may_open(label: dict) -> bool:
        if label["sensitivity"] == "open" or label["side"] == who["side"]:
            return True
        needed = label.get("purposes", [])
        return who["side"] == "advisor" and (label["sensitivity"] in ("internal", "personal") or who["purpose"] in needed)

    recall = who["purpose"] == "recall-check"
    people = "show" if who["side"] in ("quillon", "halvenwick") or (recall and "advisor-lead" in roles) else (
        "mask" if recall and "clean-team" in roles else "hide")
    readable = {place for place, label in table["labels"].items() if roles and cleared and region_fits(label) and seal_fits(label) and may_open(label)}
    if not located:
        reasons.append("we can't tell where you are calling from")
    if not roles:
        reasons.append("nobody has given you a role here")
    elif question["tool"] and question["tool"] not in tools:
        reasons.append("your role doesn't include this tool")
    if not cleared:
        reasons.append(f"you aren't cleared for the purpose '{who['purpose']}'")
    for place in question["places"] if roles and cleared else []:
        if place not in table["labels"]:
            reasons.append("this address isn't on our map")
        elif not region_fits(label := table["labels"][place]):
            where = f"you are calling from {who['region']}" if home == label["region"] else "this server doesn't stand there"
            reasons.append(f"this has to stay in the region {label['region']}, and {where}")
        elif not seal_fits(label):
            reasons.append("this is sealed: it only opens for a program with a fresh pass of its own")
        elif place not in readable and who["side"] != "advisor":
            reasons.append("this belongs to the other side of the deal")
        elif place not in readable:
            wanted = ", ".join(table["labels"][place]["purposes"])
            reasons.append(f"this is for the clean team; it needs a purpose, one of: {wanted}")
    return {
        "allow": not reasons, "reasons": sorted(set(reasons)), "tools": sorted(tools), "readable": sorted(readable),
        "people": people,
    }
