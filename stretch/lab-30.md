# Lab 30 Transfer task: solution

The clinic's appointment server has three rules. Each one gets a test that tries to break it, and one test shows
that honest use still works.

`examples/clinic.py`:

```python
"""clinic-desk: appointments at the Fernbrook clinic (Lab 30 transfer task). All names are made up."""
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

APPOINTMENTS = {
    "A-17": {"patient": "wren", "time": "09:30", "reason": "knee"},
    "A-18": {"patient": "sorrel", "time": "10:15", "reason": "blood test"},
}


def build_clinic(caller: str, may_cancel: bool = False) -> MCPServer:
    """A server for one caller. In real life, `caller` comes from a checked token, never from an argument."""
    mcp = MCPServer("clinic-desk")
    cancelled: set[str] = set()

    @mcp.tool()
    def appointment(number: str) -> str:
        """When is an appointment? Only for the patient it belongs to."""
        entry = APPOINTMENTS.get(number)
        if entry is None or entry["patient"] != caller:
            raise ToolError("there is no such appointment for you")  # the same words in both cases
        return "cancelled" if number in cancelled else entry["time"]

    @mcp.tool()
    def cancel(number: str) -> str:
        """Cancel an appointment. For the front desk only."""
        if not may_cancel:
            raise ToolError("only the front desk can cancel")
        cancelled.add(number)
        return f"cancelled {number}"

    return mcp
```

`examples/test_clinic.py`:

```python
"""Four checks for the clinic: one honest visitor, and three who try their luck."""
import pytest
from clinic import build_clinic
from mcp import Client


async def ask(tool: str, number: str, **who):
    async with Client(build_clinic(**who)) as client:
        return await client.call_tool(tool, {"number": number})


@pytest.mark.anyio
async def test_the_door_works():
    assert (await ask("appointment", "A-17", caller="wren")).content[0].text == "09:30"


@pytest.mark.anyio
async def test_nobody_sees_another_patients_appointment():
    assert (await ask("appointment", "A-18", caller="wren")).is_error


@pytest.mark.anyio
async def test_the_answer_does_not_say_whether_it_exists():
    other = await ask("appointment", "A-18", caller="wren")
    unknown = await ask("appointment", "A-99", caller="wren")
    assert other.content[0].text == unknown.content[0].text


@pytest.mark.anyio
async def test_a_patient_cannot_cancel():
    assert (await ask("cancel", "A-17", caller="wren")).is_error
```

Run them with `uv run pytest -q examples/test_clinic.py`.

The third test is the one that people miss. If "not yours" and "not found" sound different, a curious caller can
count how many appointments there are, and find out who's a patient.
