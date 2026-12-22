"""What the logbooks say, counted by code. The governance page shows it, and nobody has to take our word for it."""
import json
import tomllib
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Literal

import httpx2
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from pydantic import BaseModel, Field

from larkspur.security.audit import read_book
from larkspur.settings import Settings


class Book(BaseModel):
    """One logbook, checked line by line."""

    name: str
    lines: int = 0
    problem: str = ""
    sealed: str = ""  # when somebody last signed it


class Refusal(BaseModel):
    ts: str
    user: str
    what: str
    reason: str


class Facts(BaseModel):
    """Everything we can count. A book with a problem counts up to the line before the problem."""

    books: list[Book] = []
    decisions: int = 0
    refused: int = 0
    nameless: int = 0  # requests without a caller's name
    reasons: Counter[str] = Counter()
    tools: Counter[str] = Counter()
    people: Counter[str] = Counter()  # how answers about people went out: show, mask or hide
    last_refusals: list[Refusal] = []
    first: str = ""  # when the oldest decision was made

    @property
    def complete(self) -> bool:
        return bool(self.books) and not any(book.problem for book in self.books)


class Use(BaseModel):
    """One thing that people do with the assistant. The law looks at the use, not at the tool."""

    name: str
    used_by: str
    kind: Literal["not on the list", "ask a lawyer", "forbidden"]
    law: str
    allowed: bool
    in_charge: str = Field(min_length=3)  # a person, never a team mailbox
    can_stop_it: str


class Day(BaseModel):
    """A date in the law."""

    day: date
    what: str

    @property
    def away(self) -> int:
        return (self.day - date.today()).days


class Register(BaseModel):
    uses: list[Use]
    days: list[Day]


def register(folder: Path) -> Register:
    return Register(**tomllib.loads((folder / "ai-uses.toml").read_text(encoding="utf-8")))


def seals(folder: Path) -> list[dict]:
    path = folder / "seals.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def message(seal: dict) -> bytes:
    """What a seal signs."""
    return json.dumps([seal["book"], seal["seq"], seal["hash"], seal["at"]]).encode()


def wrong_seal(folder: Path, seal: dict, hashes: dict[int, str]) -> str:
    try:
        key = load_pem_public_key((folder / "audit-seal.pub").read_bytes())
        key.verify(bytes.fromhex(seal["signature"]), message(seal))
    except FileNotFoundError:
        return "audit-seal.pub is gone, so nobody can check the seals"
    except InvalidSignature:
        return f"the seal of {seal['at']} isn't ours"
    if seal["seq"] not in hashes:
        return f"the seal of {seal['at']} saw {seal['seq']} lines; some are missing at the end"
    if hashes[seal["seq"]] != seal["hash"]:
        return f"the seal of {seal['at']} knows another line {seal['seq']}; this book was rewritten"
    return ""


def count(facts: Facts, line: dict) -> None:
    """Add one line of a logbook to the numbers."""
    if line["event"] != "decision":
        return
    facts.decisions += 1
    facts.nameless += not line["user"]
    facts.first = min(facts.first or line["ts"], line["ts"])
    facts.tools[line["tool"] or line["method"]] += 1
    if line["allow"]:
        facts.people[line.get("people", "")] += 1
        return
    facts.refused += 1
    facts.reasons.update(line["reasons"])
    what = ", ".join(line["opens"]) or line["tool"] or line["method"]
    facts.last_refusals.append(Refusal(ts=line["ts"], user=line["user"], what=what, reason="; ".join(line["reasons"])))


def look_at_the_books(settings: Settings) -> Facts:
    """Check every book, and count on the way."""
    facts, signed = Facts(), seals(settings.compliance_dir)
    names = {path.stem for path in settings.audit_dir.glob("*.jsonl")} | {seal["book"] for seal in signed}
    for name in sorted(names):
        path, book, hashes = settings.audit_dir / f"{name}.jsonl", Book(name=name), {}
        facts.books.append(book)
        if not path.exists():
            book.problem = "this book has a seal, but it is gone"
            continue
        try:
            for line in read_book(path):
                hashes[line["seq"]] = line["hash"]
                count(facts, line)
        except ValueError as error:
            book.problem = str(error)
        book.lines = len(hashes)
        for seal in (one for one in signed if one["book"] == name):
            book.sealed = seal["at"]
            book.problem = book.problem or wrong_seal(settings.compliance_dir, seal, hashes)
    facts.last_refusals = sorted(facts.last_refusals, key=lambda one: one.ts)[-8:][::-1]
    return facts


def paused(settings: Settings) -> str:
    """Why the assistant is stopped at the moment, or "" while it works. We ask the judge itself."""
    try:
        answer = httpx2.get(f"{settings.opa_url}/v1/data/paused", timeout=settings.opa_seconds).json()
        return str(answer["result"])
    except (httpx2.HTTPError, KeyError, ValueError):
        return "the judge doesn't answer, so every answer is no"
