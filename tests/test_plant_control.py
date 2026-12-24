"""One knob: small steps, a yes, one single write, and a controller that has the last word."""
from contextlib import suppress
from decimal import Decimal

import anyio
import pytest
from mcp import Client
from mcp.types import ElicitResult
from pymodbus.client import AsyncModbusTcpClient

from larkspur.client.agent import result_text
from larkspur.mock.hall import Hall, create_hall
from larkspur.servers.plant_control import build_server
from larkspur.stores.hall import HallStore, NoAnswer, Refused


class SlowHall(Hall):
    """Never stands still, and if `slow` is set, it answers much too late."""

    def __init__(self) -> None:
        super().__init__()
        self.writes, self.slow, self.looks = 0, False, 0

    def temperature(self, target):
        self.looks += 1
        return 241 - self.looks  # another number at every single look

    async def action(self, command, start, address, count, registers, values):
        answer = await super().action(command, start, address, count, registers, values)
        if values is not None:
            self.writes += 1
            if self.slow:
                await anyio.sleep(1)
        return answer


@pytest.fixture
async def hall(settings, free_tcp_port):
    settings.side, settings.roles = "halvenwick", "halvenwick-staff"
    settings.plc_port, settings.plc_seconds = free_tcp_port, 0.3
    hall = SlowHall()
    server = create_hall("127.0.0.1", free_tcp_port, hall)
    await server.serve_forever(background=True)
    yield hall
    await server.shutdown()


async def turn(settings, degrees: str, questions: list, says: str = "accept") -> str:
    async def person(context, params) -> ElicitResult:
        questions.append(params.message)
        return ElicitResult(action=says, content={"approve": True} if says == "accept" else None)

    async with Client(build_server(settings), elicitation_callback=person) as client:
        return result_text(await client.call_tool("set_cooling", {"hall": "hall-2", "degrees": degrees}))


@pytest.mark.anyio
async def test_a_small_step_with_a_yes(settings, hall):
    questions = []
    assert "hall-2 now aims for 21.5 degrees" in await turn(settings, "21.5", questions)
    assert len(questions) == 1 and "from 22 to 21.5 degrees?" in questions[0]
    assert (await HallStore(settings).read()).set_point == Decimal("21.5")


@pytest.mark.anyio
@pytest.mark.parametrize(("degrees", "says", "why"), [
    ("21.5", "decline", "nobody said yes"),
    ("20", "accept", "at most 1.0 degrees"),
    ("99", "accept", "less than or equal to 24"),
])
async def test_what_does_not_get_through(settings, hall, degrees, says, why):
    questions = []
    assert why in await turn(settings, degrees, questions, says)
    assert hall.writes == 0 and len(questions) == (says == "decline")  # nobody is asked about something impossible


@pytest.mark.anyio
async def test_the_controller_has_the_last_word(settings, hall):
    """Even if somebody goes past our server and all its rules."""
    for degrees in ("99.9", "15", "24"):
        with pytest.raises(Refused):
            await HallStore(settings).aim_for(Decimal(degrees))
    assert (await HallStore(settings).read()).set_point == 22


@pytest.mark.anyio
async def test_no_other_command_gets_past_the_brake(settings, hall):
    """Modbus has more than one way to change a register: read and write in one go (23), or only a few bits (22)."""
    async with AsyncModbusTcpClient("127.0.0.1", port=settings.plc_port, timeout=1, retries=0) as line:
        both = await line.readwrite_registers(read_address=0, read_count=1, write_address=0, values=[900], device_id=1)
        bits = await line.mask_write_register(address=0, and_mask=0, or_mask=900, device_id=1)
    assert both.isError() and bits.isError()
    assert (await HallStore(settings).read()).set_point == 22


@pytest.mark.anyio
async def test_a_lost_answer_is_not_a_reason_to_try_again(settings, hall):
    hall.slow = True
    with suppress(NoAnswer):
        await HallStore(settings).aim_for(Decimal("21.5"))
    await anyio.sleep(3)
    assert hall.writes == 1
    assert "nobody knows whether that has worked" in await turn(settings, "21", [])


@pytest.mark.anyio
async def test_an_advisor_only_looks(settings, hall):
    settings.side, settings.roles = "advisor", "advisor-lead"
    assert "your role doesn't include" in await turn(settings, "21.5", [])
