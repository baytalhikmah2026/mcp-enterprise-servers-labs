"""Write a long, synthetic maintenance log for Halvenwick's plants. The same log every time.

Run from the project folder:  uv run python scripts/make_maintenance_log.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

TARGET = Path("dataroom/halvenwick/plants/maintenance-log.md")
MACHINES = ["filling line 1", "filling line 2", "pump assembly", "sensor bench", "packing robot", "clean-room fan"]
JOBS = [
    "filter changed, no findings",
    "yearly check done, next one in twelve months",
    "belt tightened after a noise report",
    "software updated, restarted in ten minutes",
    "seal replaced, pressure back to normal",
    "calibrated, within limits",
]
RECALL = [
    "- 2026-08-04 | North | pump assembly | stopped: pressure valve batch HV-0417 stuck during a check",
    "- 2026-08-05 | North | pump assembly | valve batch HV-0417 taken out of stock, recall prepared",
    "- 2026-08-11 | North | pump assembly | restarted with valve batch HV-0422",
]


def main() -> None:
    pick = random.Random(16)  # a fixed starting point: the same choices on every machine
    start = date(2026, 1, 5)
    lines = [
        f"- {start + timedelta(days=day)} | {plant} | {pick.choice(MACHINES)} | {pick.choice(JOBS)}"
        for day in range(269)
        for plant in ("North", "South")
    ]
    header = [
        "# Halvenwick Devices: maintenance log 2026",
        "",
        "Synthetic data for a training course. All names and dates are made up.",
        "",
    ]
    TARGET.write_text("\n".join(header + sorted(lines + RECALL)) + "\n", encoding="utf-8")
    print(f"wrote {TARGET}: {len(lines) + len(RECALL)} entries, {TARGET.stat().st_size} bytes")


if __name__ == "__main__":
    main()
