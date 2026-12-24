"""Eight clinics want the last pumps, all at the same moment, and one of them is impatient and sends its order twice.

Run from the project folder:  uv run python scripts/rush.py
"""
from uuid import uuid4

import anyio
from mcp import Client
from mcp.types import ElicitResult

from larkspur.client.agent import result_text
from larkspur.servers.inventory import build_server
from larkspur.settings import Settings

CLINICS = ["Bellmere Clinics", "Norrvik Care Homes", "Rueda Hospital Group", "O'Hara Infusion Center",
           "Dunmarrow Clinic", "Eastlode Hospital", "Fennwick House", "Greywell Hospital"]
PIECES = 20
RUSH = uuid4().hex[:6]  # so that every run of this script is a rush of its own


async def yes(context, params) -> ElicitResult:
    """In this script, a very patient person nods at everything. Only for this one experiment!"""
    return ElicitResult(action="accept", content={"approve": True})


async def main() -> None:
    settings = Settings(side="halvenwick", roles="halvenwick-staff")
    answers: list[tuple[str, str]] = []
    async with Client(build_server(settings), elicitation_callback=yes) as client:

        async def order(clinic: str) -> None:
            key = f"rush-{RUSH}-{clinic.split()[0].lower().replace("'", '')}"
            wanted = {"item": "infusion-pump", "pieces": PIECES, "clinic": clinic, "order_key": key}
            answers.append((clinic, result_text(await client.call_tool("reserve_stock", wanted))))

        async with anyio.create_task_group() as tasks:
            for clinic in [*CLINICS, CLINICS[0]]:  # the first one twice
                tasks.start_soon(order, clinic)
        for clinic, answer in sorted(answers):
            print(f"{clinic:<24} {answer.split(': ', 1)[-1] if answer.startswith('Error') else answer}")
        levels = (await client.call_tool("stock_levels", {})).structured_content["result"]
        print("\nfree now:", {level["item"]: level["free"] for level in levels}["infusion-pump"])


anyio.run(main)
