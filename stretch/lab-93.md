# Lab 93, Stretch Challenge: an alarm before the fire

A backup that nobody makes any more is the most common kind. So something has to ring when the newest one gets too old.

`scripts/backup_age.py`:

```python
"""Is the newest backup young enough? Ends with 1 if not, so that a timer or a pipeline can ring.

Run from the project folder:  uv run python scripts/backup_age.py
"""
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path

LIMIT = min(goal["rpo"] for name, goal in tomllib.loads(Path("infra/drill.toml").read_text()).items() if name != "database")

found = sorted(Path("var/backup").glob("20*"))
if not found:
    sys.exit("There is no backup at all!")
made = datetime.strptime(found[-1].name, "%Y-%m-%d-%H%M%S").replace(tzinfo=UTC)
minutes = (datetime.now(UTC) - made).total_seconds() / 60
print(f"The newest backup is {minutes:.0f} minutes old, and {LIMIT} are allowed.")
sys.exit(minutes > LIMIT)
```

Try both sides: right after a backup, it ends with 0 (`echo $?`). Then rename the newest folder to a day in the past, run it once more, and give the folder its name back.

**Why isn't the database in the calculation?** It has its diary, with a page a minute. For that, Postgres keeps its own numbers. This question tells you how old the newest page is:

```bash
docker exec c5-postgres psql -U postgres -Atc "SELECT now() - last_archived_time, failed_count FROM pg_stat_archiver"
```

The second number is the more important one. If it grows, pages don't reach the archive, and nobody notices until the day of the fire.
