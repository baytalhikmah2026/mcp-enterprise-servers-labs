"""A fire drill for the database. It really gets lost, and a stopwatch runs until a real question is answered again.

Run from the project folder, with a fresh backup:  uv run python scripts/drill.py --yes
"""
import json
import subprocess
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic

GOALS = tomllib.loads(Path("infra/drill.toml").read_text(encoding="utf-8"))["database"]
REPORT = Path("reports/drill.json")
QUESTION = ["uv", "run", "python", "scripts/call_tool.py", "--server", "larkspur-finance", "batch_report", "batch=HV-0417"]
PULSE = ["docker", "exec", "c5-postgres", "psql", "-U", "postgres", "-d", "larkspur", "-Atc",
         "SELECT extract(epoch FROM beat) FROM finance.heartbeat"]


def run(*command: str) -> str:
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"The drill stops at: {' '.join(command)}\n{done.stdout[-800:]}{done.stderr[-800:]}")
    return done.stdout


def answered() -> bool:
    """A real question, and the answer has to come from the database itself, not from the copy."""
    answer = subprocess.run(QUESTION, capture_output=True, text=True).stdout
    return "HV-0417" in answer and "deliveries" in answer and "as_of" not in answer


def forget_again() -> str:
    """A backup is a time machine: it brings back people whom we've forgotten since then."""
    if not list(Path("compliance/erasures").glob("*.json")):
        return ""  # nobody has been forgotten yet
    return run("uv", "run", "python", "scripts/forget.py", "--again")


STEPS = [
    ("the backup is brought back", lambda: run("scripts/backup.sh", "restore", "database")),
    ("the vault gets its login back", lambda: run("scripts/vault_setup.sh")),
    ("forgotten people are forgotten again", forget_again),
    ("a real question gets its answer", lambda: answered() or sys.exit("The drill stops: no proper answer yet.")),
]


def verdict(name: str, reached: float, wanted: float) -> None:
    print(f"{name}  wanted {wanted * 60:5.0f} s   reached {reached:5.0f} s   {'ok' if reached <= wanted * 60 else 'NOT REACHED'}")


def main() -> None:
    if "--yes" not in sys.argv:
        sys.exit("This throws the database away, and brings it back from the newest backup. If you mean it: --yes")
    run("scripts/backup.sh", "check")  # nobody lights a fire before the extinguisher has been checked
    if not answered():
        sys.exit("The database doesn't answer even now. Wake it up first: scripts/systems.sh data vault")

    fire, clock = datetime.now(UTC), monotonic()
    run("docker", "rm", "-f", "c5-postgres")
    run("docker", "volume", "rm", "c5-postgres-data")
    subprocess.run(["docker", "stop", "c5-heartbeat"], capture_output=True)  # or it would cover up how much is missing
    print(f"{fire:%H:%M:%S}  the database is gone")

    times, lost = {}, 0.0
    for name, step in STEPS:
        start = monotonic()
        step()
        lost = lost or fire.timestamp() - float(run(*PULSE))  # right after the first step, before anybody writes again
        times[name] = round(monotonic() - start, 1)
        print(f"{monotonic() - clock:7.1f} s  {name}")
    needed = monotonic() - clock
    subprocess.run(["docker", "start", "c5-heartbeat"], capture_output=True)

    print()
    verdict("RTO, until it works again", needed, GOALS["rto"])
    verdict("RPO, work that is lost   ", lost, GOALS["rpo"])
    REPORT.parent.mkdir(exist_ok=True)
    result = {"at": fire.isoformat(timespec="seconds"), "needed_seconds": round(needed), "lost_seconds": round(lost), "steps": times}
    REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
