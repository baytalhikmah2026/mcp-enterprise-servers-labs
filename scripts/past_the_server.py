"""Go past our MCP server, straight to the controller in hall 2. No sign-in, no judge, no person. What does it allow?

Only for the pretend hall on this computer:  uv run python scripts/past_the_server.py
"""
import anyio
from pymodbus.client import AsyncModbusTcpClient

from larkspur.settings import Settings


async def main() -> None:
    settings = Settings()
    if settings.plc_host != "127.0.0.1":
        raise SystemExit("this script only talks to the pretend hall on this computer")
    line = AsyncModbusTcpClient(settings.plc_host, port=settings.plc_port, timeout=3, retries=0)
    if not await line.connect():
        raise SystemExit("hall 2 is asleep: uv run larkspur-hall-2")
    seen = await line.read_holding_registers(0, count=4, device_id=1)
    print("reading, without any sign-in:", seen.registers)
    for name, register, value in (("set-point to 99.9", 0, 999), ("set-point down by 5.0", 0, seen.registers[0] - 50),
                                  ("a false temperature", 1, 200)):
        answer = await line.write_register(register, value, device_id=1)
        print(f"{name}: {f'refused, code {answer.exception_code}' if answer.isError() else 'done'}")
    line.close()


anyio.run(main)
