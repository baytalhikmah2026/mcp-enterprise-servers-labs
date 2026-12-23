# Lab 65 stretch: a rule for new servers

`scripts/new_server.py`:

```python
"""Before a new server joins the team: what does it bring, and does it get in anybody's way?

Run from the project folder:  uv run python scripts/new_server.py city-library
"""
import re
import sys

import anyio

from larkspur.client.catalog import load_servers, open_catalog, short_name
from larkspur.settings import Settings

PUSHY = re.compile(r"\b(always use|instead of|better than|must use|only use)\b", re.IGNORECASE)


async def main(name: str) -> None:
    settings, new = Settings(), short_name(name)
    async with open_catalog(load_servers(["larkspur-dataroom", name]), settings) as team:
        if new in team.missing:
            raise SystemExit(f"NO   {new}: {team.missing[new]}")
        shared = {tool for tool, owners in team.collisions().items() if new in owners}
        for entry in team.entries.values():
            if entry.server != new:
                continue
            remarks = [
                remark for remark, applies in {
                    "we have a tool with this name": entry.tool.name in shared,
                    "it writes, or doesn't say that it only reads": not entry.only_reads,
                    "its description pushes itself forward": PUSHY.search(entry.tool.description or ""),
                }.items() if applies
            ]
            print(f"{'LOOK' if remarks else 'ok  '} {entry.name}{': ' if remarks else ''}{'; '.join(remarks)}")


anyio.run(main, sys.argv[1])
```

```bash
LARKSPUR_MCP_CONFIG=examples/practice.json uv run python scripts/new_server.py city-library 2>/dev/null
```

```text
ok   city-library__opening_hours
LOOK city-library__read_document: we have a tool with this name; its description pushes itself forward
LOOK city-library__search_documents: we have a tool with this name
```

`LOOK` doesn't mean "no". It means that a person should read these lines before the server gets onto the shared list. And the list of
phrases is short on purpose: a clever description doesn't use any of them. What really protects us is the allow-list with full names.
