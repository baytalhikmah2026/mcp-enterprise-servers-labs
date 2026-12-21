# Lab 10 Transfer task: solution

Goal: a concierge server for the Fernbrook city library, started by the same agent and the same
check-up as the data room, through `infra/mcp/mcp.json`.

1. Create `examples/library.py`:

```python
"""city-library: a small MCP concierge for the Fernbrook city library (Lab 10 transfer task).

Run:  uv run python examples/library.py
"""
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

BOOKS = {
    "FB-101": {"title": "The Salt Road", "author": "Ilse Varga", "available": True},
    "FB-102": {"title": "Rivers of Glass", "author": "Tomas Ekwall", "available": False},
    "FB-103": {"title": "A Short History of Maps", "author": "Noor Halden", "available": True},
}

mcp = MCPServer("city-library", version="0.1.0", instructions="The Fernbrook city library's front desk. Made-up data.")


@mcp.resource("library://opening-hours", mime_type="text/plain", title="Opening hours")
def opening_hours() -> str:
    """When the library is open."""
    return "Monday to Friday 09:00-19:00, Saturday 10:00-16:00, closed on Sunday."


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def search_books(words: str) -> list[str]:
    """Find books by words from the title or the author's name, and say if each one is on the shelf now."""
    found = []
    for book_id, book in BOOKS.items():
        if words.lower() in f"{book['title']} {book['author']}".lower():
            shelf = "on the shelf" if book["available"] else "on loan"
            found.append(f"{book_id}: {book['title']} by {book['author']} ({shelf})")
    if not found:
        raise ToolError(f"no books match {words!r}; try fewer words, such as one word from the title")
    return found


if __name__ == "__main__":
    mcp.run()
```

2. Add the server to `infra/mcp/mcp.json`, after the `larkspur-dataroom` entry (mind the comma
between the two entries):

```json
    "city-library": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "python", "examples/library.py"],
      "protocolEra": "modern",
      "connectionTimeout": 60000
    }
```

3. Check it and ask it:

```bash
scripts/check_server.sh city-library
uv run larkspur-agent --server city-library "Can I borrow Rivers of Glass today?" 2>/dev/null
```

```text
ok  answers in protocol 2026-07-28
ok  lists its tools
ok  lists its resources
ok  refuses an unknown tool
All checks passed for city-library.
  step 1: search_books {"words": "Rivers of Glass"}

Rivers of Glass is currently on loan to another user. It is not available for borrowing today.
```

Why one tool and not two: a first version had `search_books` plus a separate `is_available`.
The small model stopped after the search and guessed the availability, and it guessed wrong for
"Rivers of Glass". Putting the shelf status into the search result answers the usual question in
one call. The same lesson as Lab 9: design tools for the model that will use them.
