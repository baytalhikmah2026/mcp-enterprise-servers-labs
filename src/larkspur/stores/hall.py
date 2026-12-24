"""Hall 2 through its controller. Reading is easy. Writing happens once, and then we look whether it's true."""
from decimal import Decimal

from pydantic import BaseModel, Field
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from larkspur.settings import Settings

DEVICE = 1  # one line can have many devices; ours is number 1


class Climate(BaseModel):
    """How it is in the hall right now."""

    set_point: Decimal = Field(description="what the cooling aims for, in degrees Celsius")
    temperature: Decimal = Field(description="what it is, in degrees Celsius")
    pressure: Decimal = Field(description="in the test line, in bar")
    alarm: bool


class NoAnswer(Exception):
    """The controller is silent. After reading, that's a nuisance. After writing, nobody knows what has happened."""


class Refused(Exception):
    """The controller has said no. It doesn't say more than that."""


class HallStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def talk(self, name: str, *values: int, **more: int) -> list[int]:
        """One command to the controller, and its answer. `retries=0`: nothing is ever sent a second time by itself."""
        line = AsyncModbusTcpClient(
            self.settings.plc_host, port=self.settings.plc_port, timeout=self.settings.plc_seconds, retries=0
        )
        try:
            if not await line.connect():
                raise NoAnswer(name)
            answer = await getattr(line, name)(*values, device_id=DEVICE, **more)
        except ModbusException:
            raise NoAnswer(name) from None
        finally:
            line.close()
        if answer.isError():
            raise Refused(name)
        return answer.registers

    async def read(self) -> Climate:
        """Four registers from address 0 on. They hold whole numbers, so 24.1 degrees are written as 241."""
        aim, warm, pressure, alarm = await self.talk("read_holding_registers", 0, count=4)
        return Climate(
            set_point=Decimal(aim) / 10, temperature=Decimal(warm) / 10, pressure=Decimal(pressure) / 100, alarm=bool(alarm)
        )

    async def aim_for(self, degrees: Decimal) -> None:
        await self.talk("write_register", 0, int(degrees * 10))
