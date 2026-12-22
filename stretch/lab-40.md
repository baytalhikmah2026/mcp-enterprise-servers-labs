# Lab 40 transfer task: a museum's archive

`examples/museum.py`:

```python
"""A museum's front door: one tool that asks the catalogue and the photo archive at the same moment."""
from collections.abc import Awaitable, Callable
from typing import Any

import anyio
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

Source = Callable[[str], Awaitable[Any]]


class ObjectFile(BaseModel):
    """What the museum knows about one object."""

    catalogue: dict[str, Any] | None
    photos: list[str] = Field(description="pointers to the photos, not the photos")
    not_available: dict[str, str] = Field(description="places without an answer, and why")


def build_museum(sources: dict[str, Source], seconds: float = 2) -> MCPServer:
    mcp = MCPServer("museum")

    @mcp.tool()
    async def object_file(number: str) -> ObjectFile:
        """Everything about one object: its entry in the catalogue, and where its photos are."""
        found: dict[str, Any] = {}
        missing: dict[str, str] = {}

        async def one(name: str, ask: Source) -> None:
            try:
                with anyio.fail_after(seconds):
                    found[name] = await ask(number)
            except ToolError as error:
                missing[name] = str(error)
            except Exception:
                missing[name] = "no answer"

        async with anyio.create_task_group() as tasks:
            for name, ask in sources.items():
                tasks.start_soon(one, name, ask)
        return ObjectFile(catalogue=found.get("catalogue"), photos=found.get("photos", []), not_available=missing)

    return mcp
```

`examples/test_museum.py`:

```python
"""Three visits to the archive."""
import anyio
import pytest
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError

from museum import build_museum


async def catalogue(number):
    if number != "M-12":
        raise ToolError(f"there is no object {number}")
    return {"name": "Lantern", "year": 1781}


async def photos(number):
    return [f"archive://photos/{number}/front.jpg"]


async def asleep(number):
    await anyio.sleep(60)


async def visit(number, **sources):
    async with Client(build_museum(sources, seconds=0.1)) as client:
        return (await client.call_tool("object_file", {"number": number})).structured_content


@pytest.mark.anyio
async def test_both_places_answer():
    found = await visit("M-12", catalogue=catalogue, photos=photos)
    assert found["catalogue"]["name"] == "Lantern" and found["photos"] and not found["not_available"]


@pytest.mark.anyio
async def test_the_photo_archive_is_asleep():
    found = await visit("M-12", catalogue=catalogue, photos=asleep)
    assert found["catalogue"] and found["not_available"] == {"photos": "no answer"}


@pytest.mark.anyio
async def test_an_unknown_number_gets_a_reason():
    found = await visit("M-99", catalogue=catalogue, photos=photos)
    assert found["not_available"] == {"catalogue": "there is no object M-99"}


@pytest.fixture
def anyio_backend():
    return "asyncio"
```

```bash
uv run pytest -q examples/test_museum.py
```

You've just built the heart of `lake.py` a second time, for a world without pumps. Ask everybody at once, wait only so
long, and say who's missing.
