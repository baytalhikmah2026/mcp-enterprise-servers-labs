# Lab 45 stretch: who hears "no" all the time?

`scripts/alarms.py`:

```python
"""Find callers who were refused many times in a short while.

Run from the project folder:  uv run python scripts/alarms.py
"""
from collections import defaultdict, deque
from datetime import datetime, timedelta

from larkspur.security.audit import read_book
from larkspur.settings import Settings

MANY, WHILE = 5, timedelta(minutes=10)

for path in sorted(Settings().audit_dir.glob("*.jsonl")):
    recent: dict[str, deque] = defaultdict(deque)
    for line in read_book(path):
        if line["event"] != "decision" or line["allow"]:
            continue
        times, now = recent[line["user"]], datetime.fromisoformat(line["ts"])
        times.append(now)
        while times[0] < now - WHILE:
            times.popleft()
        if len(times) == MANY:  # exactly: one alarm, not one per further try
            print(f"{path.stem}: {line['user']} heard {MANY} times no since {times[0]:%Y-%m-%d %H:%M}")
```

To try it, ask five times for something that isn't yours:

```bash
for i in 1 2 3 4 5; do uv run python scripts/call_tool.py read_document document=quillon/research/pipeline; done
uv run python scripts/alarms.py
```

An alarm isn't a verdict. Most of the time it's a program with a wrong setting, and somebody will be glad that you call.
