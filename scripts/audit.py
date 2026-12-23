"""Work with the logbooks in var/audit: check them, seal them, or look something up.

Run from the project folder:
  uv run python scripts/audit.py verify
  uv run python scripts/audit.py seal
  uv run python scripts/audit.py show supply-agreement
  uv run python scripts/audit.py show --run <run_id>
"""
import argparse
import json
import sys
from datetime import UTC, datetime

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat, PublicFormat, load_pem_private_key,
)

from larkspur.compliance import look_at_the_books, message
from larkspur.security.audit import read_book
from larkspur.settings import SECRETS_FILE, Settings

SETTINGS = Settings()
BOOKS = SETTINGS.audit_dir
KEY = SECRETS_FILE.with_name("audit-seal.pem")  # secret, so outside the project
PUBLIC_KEY, SEALS = (SETTINGS.compliance_dir / name for name in ("audit-seal.pub", "seals.jsonl"))  # both go into Git


def verify() -> bool:
    books = look_at_the_books(SETTINGS).books
    for book in books:
        print(f"{book.name:<18} {book.lines:>5} lines  {'PROBLEM: ' + book.problem if book.problem else 'ok'}")
    return not any(book.problem for book in books)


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


def show_run(run_id: str) -> None:
    """One question, from the start to the end, collected from all the books and put in order."""
    lines = [line for path in BOOKS.glob("*.jsonl") for line in read_book(path) if line.get("run_id") == run_id]
    for line in sorted(lines, key=lambda line: line["ts"]):
        if line["event"] == "decision" and (line["tool"] or line["opens"]):
            verdict = "yes" if line["allow"] else "NO: " + "; ".join(line["reasons"])
            print(f"{line['ts'][11:19]}  {line['server']:<10} {line['tool'] or line['opens'][0]:<20} {verdict}")
        elif "what" in line:
            print(f"{line['ts'][11:19]}  {'analyst':<10} {line['event']:<20} {line['what']}  {line.get('answer', '')}".rstrip())


parser = argparse.ArgumentParser(description="Check, seal or search the logbooks.")
parser.add_argument("job", choices=["verify", "seal", "show"])
parser.add_argument("words", nargs="?", default="", help="for show: part of an address, or a name")
parser.add_argument("--run", default="", help="for show: everything that belongs to one run")
args = parser.parse_args()
if args.job == "verify":
    sys.exit(0 if verify() else 1)
if args.job == "seal":
    seal()
else:
    show_run(args.run) if args.run else show(args.words)
