# Lab 20 Transfer task: solution

Goal: a museum guide, `examples/museum.py`, with its own tests.

1. The server, `examples/museum.py`:

```python
"""museum-guide: a small MCP server for the Fernbrook town museum (Lab 20 transfer task)."""
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

EXHIBITS = {
    "river clock": {"room": 2, "open": True},
    "glass orchard": {"room": 5, "open": False},
    "first pump": {"room": 3, "open": True},
}


def build_museum() -> MCPServer:
    mcp = MCPServer("museum-guide", version="0.1.0")

    @mcp.tool()
    def find_exhibit(name: str) -> str:
        """Say which room an exhibit is in, and whether that room is open today."""
        exhibit = EXHIBITS.get(name.strip().lower())
        if exhibit is None:
            raise ToolError(f"no exhibit called {name!r}; we have: {', '.join(EXHIBITS)}")
        return f"{name}: room {exhibit['room']}, {'open' if exhibit['open'] else 'closed'} today"

    return mcp
```

2. The tests, `examples/test_museum.py`:

```python
"""Tests for the museum guide.  Run:  uv run pytest -q examples"""
import pytest
from mcp import Client
from museum import build_museum

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def guide():
    async with Client(build_museum(), raise_exceptions=True) as client:
        yield client


@pytest.mark.parametrize(
    ("name", "expected"),
    [("river clock", "room 2, open today"), ("Glass Orchard", "room 5, closed today")],
)
async def test_finds_an_exhibit(guide, name, expected):
    result = await guide.call_tool("find_exhibit", {"name": name})
    assert expected in result.content[0].text


async def test_unknown_exhibit_names_the_real_ones(guide):
    result = await guide.call_tool("find_exhibit", {"name": "dinosaur"})
    assert result.is_error
    assert "river clock" in result.content[0].text
```

Try it:

```bash
uv run pytest -q examples
```

```text
...                                                                      [100%]
3 passed
```

What came along from Module 2: a refusal that lists the valid names, a function that builds a fresh server, and tests that need no second process.
