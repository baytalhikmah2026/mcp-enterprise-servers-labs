"""A pretend controller for the cooling of hall 2, plant North. It speaks Modbus, as real ones do. Never connect a real one!

Run:  uv run larkspur-hall-2
"""
import logging
import math
import time

import anyio
from pymodbus.constants import ExcCodes
from pymodbus.server import ModbusTcpServer
from pymodbus.simulator import DataType, SimData, SimDevice

from larkspur.logs import setup_logging
from larkspur.settings import Settings

log = logging.getLogger(__name__)
SET_POINT, TEMPERATURE, PRESSURE, ALARM = range(4)  # what lies in which register
LOWEST, HIGHEST, STEP = 180, 240, 10  # tenths of a degree, because a register only holds whole numbers


class Hall:
    """Knows how warm it is, and how fast that changes. It takes a minute until the cooling has caught up."""

    def __init__(self) -> None:
        self.warm, self.since = 241, time.monotonic()

    def temperature(self, target: int) -> int:
        gone = time.monotonic() - self.since
        return round(target + (self.warm - target) * math.exp(-gone / 20))

    async def action(self, command, start, address, count, registers, values) -> ExcCodes | None:
        """The controller's own brake. It sees every request before anything happens, no matter who sent it."""
        now = self.temperature(registers[SET_POINT - start])
        registers[TEMPERATURE - start], registers[ALARM - start] = now, int(now > 300)
        if values is None or address != SET_POINT:  # no new values: somebody is only reading, and that's always fine
            return None
        wanted, old = values[0], registers[SET_POINT - start]
        if count != 1 or not LOWEST <= wanted <= HIGHEST or abs(wanted - old) > STEP:
            log.warning("refused: set-point %.1f, it stays at %.1f", wanted / 10, old / 10)
            return ExcCodes.ILLEGAL_VALUE
        self.warm, self.since = now, time.monotonic()
        log.info("new set-point: %.1f", wanted / 10)
        return None


def create_hall(host: str, port: int, hall: Hall | None = None) -> ModbusTcpServer:
    registers = [
        SimData(SET_POINT, values=220, datatype=DataType.UINT16),
        SimData(TEMPERATURE, values=[241, 210, 0], datatype=DataType.UINT16, readonly=True),  # and pressure, and alarm
    ]
    return ModbusTcpServer(SimDevice(id=1, simdata=registers, action=(hall or Hall()).action), address=(host, port))


async def serve(settings: Settings) -> None:
    log.info("hall 2 listens on port %d", settings.plc_port)
    await create_hall(settings.plc_host, settings.plc_port).serve_forever()


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    anyio.run(serve, settings)
