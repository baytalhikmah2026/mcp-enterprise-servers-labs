"""Ask the data room what the company register says, as the agent or as yourself.

Run from the project folder:  uv run python scripts/partner_filing.py [--login] halvenwick
"""
import sys

import anyio

from larkspur.client.agent import connect, load_server
from larkspur.settings import Settings


async def main() -> None:
    settings = Settings(login="--login" in sys.argv)
    async with connect(load_server("larkspur-dataroom-http"), settings) as client:
        result = await client.call_tool("partner_filing", {"company": sys.argv[-1]})
        print(result.content[0].text)


anyio.run(main)
