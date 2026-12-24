"""JSON against MessagePack: the same three things, packed and unpacked, with one stopwatch.

Run from the project folder:  uv run python scripts/formats.py
"""
import json
import random
from collections.abc import Callable
from pathlib import Path

import msgpack
from pydantic_core import from_json, to_json

from larkspur.perf.stopwatch import measure, this_computer

RUNS = 200
dice = random.Random(75)  # always the same "random" numbers, so everybody measures the same things
THINGS = {
    "a table, 1,000 rows": [
        {"batch": f"HV-{n:04}", "units": dice.randint(1, 5000), "price": round(dice.uniform(5, 90), 2), "released": n % 7 != 0}
        for n in range(1000)
    ],
    "a contract, plain text": Path("dataroom/halvenwick/contracts/supply-agreement.md").read_text(encoding="utf-8"),
    "one vector": [dice.uniform(-1, 1) for _ in range(768)],
}
FORMATS: dict[str, tuple[Callable, Callable]] = {
    "json (Python)": (lambda thing: json.dumps(thing, separators=(",", ":")).encode(), json.loads),
    "json (pydantic)": (to_json, from_json),
    "msgpack": (msgpack.packb, msgpack.unpackb),
}


def microseconds(work: Callable[[], object]) -> str:
    times = measure(work, runs=RUNS)
    return f"{times.median * 1e6:9.0f}{times.p95 * 1e6:7.0f}"


print(f"{this_computer()}\nMedian and P95 of {RUNS} runs, in microseconds.\n")
print(f"{'':26}{'bytes':>8}{'pack':>9}{'P95':>7}{'unpack':>9}{'P95':>7}")
for name, thing in THINGS.items():
    print(name)
    for title, (pack, unpack) in FORMATS.items():
        packed = pack(thing)
        assert unpack(packed) == thing  # nothing may get lost
        print(f"  {title:24}{len(packed):>8,}{microseconds(lambda: pack(thing))}{microseconds(lambda: unpack(packed))}")
