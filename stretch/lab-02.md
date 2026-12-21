# Lab 2 Stretch Challenge: solution

Goal: `uv run python scripts/doctor.py --quiet` prints only the lines that need fixing (and the last line).

Add `argparse` at the top of `scripts/doctor.py`:

```python
import argparse
```

Then let `main()` read the option and skip the `ok` lines:

```python
def main() -> int:
    parser = argparse.ArgumentParser(description="Check the data room's toolchain")
    parser.add_argument("--quiet", action="store_true", help="print only what needs fixing")
    quiet = parser.parse_args().quiet

    def report(ok: bool, text: str) -> None:
        if not (quiet and ok):
            print(f"{'ok' if ok else '!!'}  {text}")

    problems = 0
    python = ".".join(str(n) for n in sys.version_info[:3])
    ok = sys.version_info[:2] == (3, 14)
    problems += not ok
    report(ok, f"python   {python}")
    for name, (command, wanted) in TOOLS.items():
        found = version_of(command)
        ok = found is not None and wanted in found
        problems += not ok
        report(ok, f"{name:<8} {found or 'not found'}")
    ram = memory_gb()
    disk = shutil.disk_usage(".").free / 1e9
    report(ram >= 12, f"memory   {ram:.1f} GB (16 GB recommended)")
    report(disk >= 40, f"disk     {disk:.1f} GB free (40 GB recommended)")
    print("All set." if problems == 0 else f"{problems} tool(s) to fix, see the lab's Troubleshooting.")
    return 1 if problems else 0
```

With everything installed, `--quiet` prints only `All set.`. The inner function `report` is the one
place that decides whether a line is shown, so every check stays one line.
