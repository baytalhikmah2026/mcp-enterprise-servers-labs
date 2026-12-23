# Lab 64 stretch: show me what you remember

`scripts/memories.py`:

```python
"""What does the assistant remember about my work? Look, and throw away what isn't right.

Run from the project folder:
  uv run python scripts/memories.py
  uv run python scripts/memories.py forget recall-limit
"""
import sys
from datetime import UTC, datetime

import anyio

from larkspur.client.connection import connect, load_server, result_text


async def main(words: list[str]) -> None:
    async with connect(load_server("larkspur-memory")) as memory:
        if words[:1] == ["forget"]:
            print(result_text(await memory.call_tool("forget_memory", {"topic": words[1]})))
            return
        for topic in (await memory.call_tool("list_memories", {})).structured_content["result"]:
            found = (await memory.call_tool("recall", {"topic": topic})).structured_content
            days = (datetime.fromisoformat(found["expires_at"]) - datetime.now(UTC)).days
            print(f"{topic} ({days} days left, from {found['source']})\n  {found['text']}")


anyio.run(main, sys.argv[1:])
```

```bash
uv run python scripts/memories.py 2>/dev/null
```

```text
recall-limit (29 days left, from local)
  Halvenwick reports a recall to the authority from 50 affected pumps on.
```

And away with it:

```bash
uv run python scripts/memories.py forget recall-limit 2>/dev/null
```

There's no AI in this program, on purpose. A person looks at what the assistant has written down about their work, and decides what
stays. Every assistant that remembers should have a page like this.
