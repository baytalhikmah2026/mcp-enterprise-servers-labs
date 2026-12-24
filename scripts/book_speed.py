"""How many lines a second can go into one logbook? Every copy of the data room writes into the same one.

Run from the project folder:  uv run python scripts/book_speed.py
"""
from pathlib import Path

from larkspur.perf.stopwatch import measure, this_computer
from larkspur.security.audit import Logbook

book = Logbook(Path("var/perf"), "practice")
book.path.unlink(missing_ok=True)
times = measure(lambda: book.add({"event": "practice", "tool": "list_documents"}), runs=300)
lines = 1 / times.median
print(f"{this_computer()}\none line: median {times.median * 1000:.1f} ms, P95 {times.p95 * 1000:.1f} ms")
print(f"that's at most {lines:.0f} lines a second. A call writes two, so: about {lines / 2:.0f} calls a second")
