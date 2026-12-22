"""The front door, with servers made of paper behind it."""
import re
from pathlib import Path

import pytest
from mcp import Client
from mcp.server.mcpserver.exceptions import ToolError

from larkspur.lake import Lake
from larkspur.servers.gateway import build_server

REPORT = {"batch": "HV-0417", "part": "pressure valve", "supplier": "Corvane Valves", "pumps_delivered": 298}
FILES = [
    {"key": "halvenwick/inspections/HV-0417.pdf", "type": "application/pdf", "size": 900},
    {"key": "shared/merger-timetable.txt", "type": "text/plain", "size": 700},
]


class PaperLake(Lake):
    """Knows its answers by heart. `asleep` are the servers that don't answer."""

    def __init__(self, settings, *asleep):
        super().__init__(settings)
        self.asleep, self.asked = asleep, []

    async def ask(self, name, tool, arguments):
        self.asked.append((name, arguments))
        if name in self.asleep:
            raise ConnectionError("asleep")
        if arguments == {"batch": "HV-9999"}:
            raise ToolError("there is no batch HV-9999")
        return {"finance": REPORT, "blobs": FILES, "ip-library": [{"text": "a sticky spring"}]}[name]


async def call(settings, lake, tool, **arguments):
    async with Client(build_server(settings, lake=lake)) as client:
        return await client.call_tool(tool, arguments)


@pytest.mark.anyio
async def test_three_places_make_one_file(settings):
    lake = PaperLake(settings)
    found = (await call(settings, lake, "batch_file", batch="HV-0417")).structured_content
    assert found["report"]["pumps_delivered"] == 298 and found["research"] and found["not_available"] == {}
    assert [file["uri"] for file in found["files"]] == ["s3://deal-files/halvenwick/inspections/HV-0417.pdf"]
    assert ("ip-library", {"question": "problems with the pressure valve"}) in lake.asked


@pytest.mark.anyio
async def test_a_sleeping_server_is_named_and_the_rest_arrives(settings):
    lake = PaperLake(settings, "ip-library")
    found = (await call(settings, lake, "batch_file", batch="HV-0417")).structured_content
    assert found["report"] and found["files"] and found["not_available"] == {"ip-library": "no answer"}


@pytest.mark.anyio
async def test_a_no_keeps_its_reason(settings):
    found = (await call(settings, PaperLake(settings), "batch_file", batch="HV-9999")).structured_content
    assert found["report"] is None and found["not_available"] == {"finance": "there is no batch HV-9999"}


@pytest.mark.anyio
async def test_nobody_gets_through_without_a_token(settings):
    with pytest.raises(ToolError, match="only works with a token"):
        await Lake(settings).ask("finance", "batch_report", {"batch": "HV-0417"})


@pytest.mark.anyio
async def test_the_gateways_guard_knows_every_argument(settings):
    rules = Path("infra/waf/gateway.conf").read_text(encoding="utf-8")
    known = set(re.search(r"arguments\\\.\(\?!\((.+?)\)", rules).group(1).split("|"))
    async with Client(build_server(settings, lake=PaperLake(settings))) as client:
        used = {name for tool in (await client.list_tools()).tools for name in tool.input_schema["properties"]}
    assert used == known
