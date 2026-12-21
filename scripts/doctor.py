"""Check the data room's toolchain: the versions this course uses, memory and disk.

Run from the project folder:  uv run python scripts/doctor.py
"""
import os
import shutil
import subprocess
import sys

# tool name -> (command that prints its version, the version this course uses)
TOOLS = {
    "uv": (["uv", "--version"], "0.14"),
    "node": (["node", "--version"], "v26"),
    "npx": (["npx", "--version"], ""),
    "docker": (["docker", "--version"], ""),
    "compose": (["docker", "compose", "version", "--short"], "5."),
    "git": (["git", "--version"], ""),
}


def version_of(command: list[str]) -> str | None:
    """First line a command prints, or None if the command is missing or fails."""
    if shutil.which(command[0]) is None:
        return None
    result = subprocess.run(command, capture_output=True, text=True)
    lines = (result.stdout or result.stderr).strip().splitlines()
    return lines[0] if result.returncode == 0 and lines else None


def memory_gb() -> float:
    """Total memory of this machine (or of the WSL 2 virtual machine) in GB."""
    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9


def main() -> int:
    problems = 0
    python = ".".join(str(n) for n in sys.version_info[:3])
    ok = sys.version_info[:2] == (3, 14)
    problems += not ok
    print(f"{'ok' if ok else '!!'}  python   {python}")
    for name, (command, wanted) in TOOLS.items():
        found = version_of(command)
        ok = found is not None and wanted in found
        problems += not ok
        print(f"{'ok' if ok else '!!'}  {name:<8} {found or 'not found'}")
    ram = memory_gb()
    disk = shutil.disk_usage(".").free / 1e9
    print(f"{'ok' if ram >= 12 else '!!'}  memory   {ram:.1f} GB (16 GB recommended)")
    print(f"{'ok' if disk >= 40 else '!!'}  disk     {disk:.1f} GB free (40 GB recommended)")
    print("All set." if problems == 0 else f"{problems} tool(s) to fix, see the lab's Troubleshooting.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
