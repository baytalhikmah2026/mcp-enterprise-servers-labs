# Lab 86, Stretch Challenge: somebody keeps an eye on the hall

```bash
nano scripts/watch_hall.py
```

```python
"""Look at hall 2 every few seconds, and speak up when it's too warm. It suggests; it never turns the knob.

Run from the project folder:  uv run python scripts/watch_hall.py
"""
from datetime import datetime
from decimal import Decimal

import anyio

from larkspur.settings import Settings
from larkspur.stores.hall import HallStore, NoAnswer


async def main() -> None:
    store = HallStore(Settings())
    while True:
        clock = f"{datetime.now():%H:%M:%S}"
        try:
            now = await store.read()
        except NoAnswer:
            print(f"{clock}  🔔 no answer from the hall. Somebody should go and look.")
        else:
            if now.temperature - now.set_point > 1:
                better = max(Decimal(18), now.set_point - Decimal("0.5"))
                print(f"{clock}  🔔 {now.temperature} degrees, it should be {now.set_point}. Suggestion: {better}")
            else:
                print(f"{clock}  {now.temperature} degrees, all is well")
        await anyio.sleep(5)


anyio.run(main)
```

**Why don't we just skip the silence?** Because it's perhaps the most important message of all. A guard who falls asleep doesn't ring either.
A program that only speaks up when it's too warm can't be told apart from one that has crashed.
