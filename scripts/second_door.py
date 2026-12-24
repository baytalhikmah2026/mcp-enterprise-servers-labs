"""Does our hospital server have a second door? Knock, look at what it offers, and ask it something it shouldn't tell.

Run from the project folder:  uv run python scripts/second_door.py
"""
import anyio
import httpx2
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.settings import Settings

DOOR = Settings().fhir_url.removesuffix("/fhir") + "/mcp/messages"


async def main() -> None:
    try:
        async with Client(DOOR, mode="legacy") as client:
            tools = (await client.list_tools()).tools
            print(f"The door is open. Nobody has asked who we are.\n{len(tools)} tools: {', '.join(tool.name for tool in tools)}")
            answer = await client.call_tool("read-fhir-resource", {"resourceType": "ResearchSubject", "id": "qb17-301-007"})
            print(result_text(answer)[:600])
    except* Exception:  # noqa: BLE001  (whatever stands in the way: we're not getting in)
        httpx2.get(f"{Settings().fhir_url}/metadata", timeout=20).raise_for_status()  # is the hospital awake at all?
        print("The hospital is awake, and nobody opens. There's no door here.")


anyio.run(main)
