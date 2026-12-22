"""Forget a person, after a person has decided it. Run from the project folder:

  uv run python scripts/forget.py P-3f9a --decided-by "Tobias Reyes" --because "asked for it; the recall file keeps the facts"
  uv run python scripts/forget.py --again      after a restore or a reload: repeat what was forgotten before
"""
import argparse
import re
import sys
from pathlib import Path

from larkspur.erasure import SEAL_KEY, forget, mentions, notes, places, receipts, write_receipt
from larkspur.security.audit import Logbook
from larkspur.settings import Settings

parser = argparse.ArgumentParser(description="Forget a person in every store.")
parser.add_argument("person", nargs="?", default="", help="the number, for example P-3f9a. Never the name")
parser.add_argument("--decided-by", default="")
parser.add_argument("--because", default="")
parser.add_argument("--again", action="store_true")
args = parser.parse_args()
settings = Settings()
if not SEAL_KEY.exists():
    sys.exit("There is no key to sign with yet. Run: uv run python scripts/audit.py seal")

if args.again:
    jobs = [(one["person"], one["decided_by"], one["because"]) for one in receipts(settings.compliance_dir)]
elif re.fullmatch(r"P-[0-9a-f]{4}", args.person) and args.decided_by and args.because:
    jobs = [(args.person, args.decided_by, args.because)]
else:
    parser.error("a number like P-3f9a, --decided-by and --because are needed")

book = Logbook(settings.audit_dir, "erasure")
for person, decided_by, because in jobs:
    steps: list[dict] = []
    try:
        stores = places(settings)
        name = stores[-1].person(person)  # only to look for it; it is never written down
        forget(person, stores, steps)
    except Exception as error:  # a store that sleeps may still hold a copy: then we aren't finished
        book.add({"event": "erasure", "person": person, "done": False, "problem": type(error).__name__, "steps": steps})
        sys.exit(f"NOT finished: {type(error).__name__}: {str(error)[:200]}\nWake up every store, and run it again.")
    for step in steps:
        print(f"{step['place']:<12} found {step['found']:>2}   left {step['left']}   {step['remains']}")
    look_at = mentions(name, settings.dataroom_dir, *(Path(one) for one in ("ip-library", "deal-files", "infra")))
    look_at += notes(name, settings)
    for path in look_at:
        print(f"Please read:  {path}  still has the name in it")
    book.add({"event": "erasure", "person": person, "done": True, "steps": steps})
    if not args.again:
        receipt = {"person": person, "decided_by": decided_by, "because": because, "steps": steps, "to_read": look_at}
        print("Receipt:     ", write_receipt(settings.compliance_dir, receipt).as_posix())
