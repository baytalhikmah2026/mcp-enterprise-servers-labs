# Lab 39 stretch: clear one side's jars

`scripts/clear_cache.py`:

```python
"""Take everything of one side off the shelf, on all servers.

Run from the project folder:  uv run python scripts/clear_cache.py quillon
"""
import argparse

import anyio
from redis.asyncio import Redis

from larkspur.security.auth import SIDES
from larkspur.settings import Settings


async def main(side: str) -> None:
    async with Redis.from_url(Settings().cache_url) as shelf:
        labels = [label async for label in shelf.scan_iter(match=f"cache:*:{side}:*")]
        if labels:
            await shelf.unlink(*labels)
    print(f"{len(labels)} jar(s) of {side} cleared")


parser = argparse.ArgumentParser(description="Clear one side's cached answers.")
parser.add_argument("side", choices=[*SIDES, "everyone"])
anyio.run(main, parser.parse_args().side)
```

`scan_iter` walks along the shelf in small steps, so nobody has to wait for us. (The command `KEYS` would do it in one
go, and hold up every other caller meanwhile.) It works because the side stands on the label in plain text. If it were
only inside the fingerprint, we'd have to throw away everything.
