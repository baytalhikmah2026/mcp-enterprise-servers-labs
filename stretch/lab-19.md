# Lab 19 Stretch Challenge: solution

Goal: the list of resources in pages of five, cut by a second middleware.

1. A new file, `src/larkspur/list_pages.py`:

```python
"""Send the list of resources one page at a time."""
from mcp import MCPError
from mcp.server import MethodMiddleware
from mcp.types import INVALID_PARAMS

from larkspur.paging import one_page


class ListPages(MethodMiddleware):
    """Cuts the finished list into pages on its way out."""

    def __init__(self, size: int) -> None:
        self.size = size

    async def on_list_resources(self, ctx, params, call_next):
        result = await call_next(ctx, params)
        try:
            result.resources, result.next_cursor = one_page(result.resources, params.cursor, self.size)
        except ValueError:
            raise MCPError(code=INVALID_PARAMS, message="unknown cursor") from None
        return result
```

2. In `src/larkspur/servers/dataroom.py`, import it and put it behind the first one:

```python
from larkspur.list_pages import ListPages
```

```python
        middleware=[record_requests, ListPages(settings.page_size)],
```

3. A client that follows the pages, `scripts/all_resources.py`:

```python
"""Fetch every page of the resource list.  Run:  uv run python scripts/all_resources.py"""
import anyio
from mcp import Client

from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings


async def main() -> None:
    async with Client(build_server(Settings(watch_seconds=0))) as client:
        cursor, number = None, 0
        while cursor or not number:
            page = await client.list_resources(cursor=cursor)
            cursor, number = page.next_cursor, number + 1
            print(f"page {number}: {len(page.resources)} resources")


anyio.run(main)
```

Try it:

```bash
uv run python scripts/all_resources.py 2>/dev/null
```

```text
page 1: 5 resources
page 2: 2 resources
```

The order in the list matters. `record_requests` is first, so it stands at the very outside and also measures the time the paging takes.
