"""Work with the logbooks in var/audit: check them, seal them, or look something up.

Run from the project folder:
  uv run python scripts/audit.py verify
  uv run python scripts/audit.py seal
  uv run python scripts/audit.py show supply-agreement
"""
import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat, PublicFormat, load_pem_private_key, load_pem_public_key,
)

from larkspur.security.audit import read_book
from larkspur.settings import SECRETS_FILE, Settings

BOOKS = Settings().audit_dir
KEY = SECRETS_FILE.with_name("audit-seal.pem")  # secret, so outside the project
PUBLIC_KEY, SEALS = Path("compliance/audit-seal.pub"), Path("compliance/seals.jsonl")  # both go into Git


def message(seal: dict) -> bytes:
    return json.dumps([seal["book"], seal["seq"], seal["hash"], seal["at"]]).encode()


def seals() -> list[dict]:
    return [json.loads(line) for line in SEALS.read_text().splitlines()] if SEALS.exists() else []


def check(path: Path) -> tuple[int, str | None]:
    """How many lines are fine, and what is wrong, if anything."""
    hashes = {0: ""}
    try:
        for line in read_book(path):
            hashes[line["seq"]] = line["hash"]
    except ValueError as error:
        return len(hashes) - 1, str(error)
    for seal in (one for one in seals() if one["book"] == path.stem):
        try:
            load_pem_public_key(PUBLIC_KEY.read_bytes()).verify(bytes.fromhex(seal["signature"]), message(seal))
        except InvalidSignature:
            return len(hashes) - 1, f"the seal of {seal['at']} isn't ours"
        if seal["seq"] not in hashes:
            return len(hashes) - 1, f"the seal of {seal['at']} saw {seal['seq']} lines; some are missing at the end"
        if hashes[seal["seq"]] != seal["hash"]:
            return len(hashes) - 1, f"the seal of {seal['at']} knows another line {seal['seq']}; this book was rewritten"
    return len(hashes) - 1, None


def verify() -> bool:
    problems = {path.stem: check(path) for path in sorted(BOOKS.glob("*.jsonl"))}
    for missing in {seal["book"] for seal in seals()} - set(problems):
        problems[missing] = (0, "this book has a seal, but it is gone")
    for name, (lines, problem) in problems.items():
        print(f"{name:<18} {lines:>5} lines  {'PROBLEM: ' + problem if problem else 'ok'}")
    return not any(problem for _, problem in problems.values())


def seal() -> None:
    """Sign the newest line of every book. Whoever changes the book later doesn't have this key."""
    if not verify():
        raise SystemExit("A book with a problem doesn't get a seal.")
    if not KEY.exists():
        key = Ed25519PrivateKey.generate()
        KEY.touch(mode=0o600)
        KEY.write_bytes(key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    key = load_pem_private_key(KEY.read_bytes(), password=None)
    PUBLIC_KEY.parent.mkdir(exist_ok=True)
    PUBLIC_KEY.write_bytes(key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
    with SEALS.open("a") as file:
        for path in sorted(BOOKS.glob("*.jsonl")):
            *_, last = read_book(path)
            new = {"book": path.stem, "seq": last["seq"], "hash": last["hash"]}
            new["at"] = datetime.now(UTC).isoformat(timespec="seconds")
            new["signature"] = key.sign(message(new)).hex()
            file.write(json.dumps(new) + "\n")
    print(f"Sealed. Now put it out of reach: git add compliance && git commit -m 'Seal of {new['at'][:10]}'")


def show(words: str) -> None:
    """Every decision about things with these words in their address, or in the caller's name."""
    for path in sorted(BOOKS.glob("*.jsonl")):
        for line in read_book(path):
            if line["event"] == "decision" and words in " ".join([line["user"], *line["opens"]]):
                verdict = "yes" if line["allow"] else "NO: " + "; ".join(line["reasons"])
                what = ", ".join(line["opens"]) or line["tool"] or line["method"]
                print(f"{line['ts'][:19]}  {line['user']:<30} {line['purpose'] or '-':<17} {what}  {verdict}")


parser = argparse.ArgumentParser(description="Check, seal or search the logbooks.")
parser.add_argument("job", choices=["verify", "seal", "show"])
parser.add_argument("words", nargs="?", default="", help="for show: part of an address, or a name")
args = parser.parse_args()
if args.job == "verify":
    sys.exit(0 if verify() else 1)
seal() if args.job == "seal" else show(args.words)
