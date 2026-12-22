"""Subscribe to the data room and print what changes, until Ctrl+C.

Run from the project folder:  uv run python scripts/watch.py quillon/finance/q3-summary
"""
import sys

import anyio
from mcp import Client, StdioServerParameters
from mcp.client.subscriptions import ResourceUpdated

SERVER = StdioServerParameters(command="uv", args=["run", "larkspur-dataroom"])
HEALTH = "dataroom://shared/status/health"


async def main(document: str) -> None:
    watched = f"dataroom://{document}"
    async with Client(SERVER) as client:
        async with client.listen(resources_list_changed=True, resource_subscriptions=[watched, HEALTH]) as events:
            print(f"listening for {watched}, the health note and new documents", flush=True)
            async for event in events:
                if isinstance(event, ResourceUpdated):
                    text = (await client.read_resource(event.uri)).contents[0].text
                    print(f"changed   {event.uri}\n          now ends with: {text.splitlines()[-1]}", flush=True)
                else:
                    count = len((await client.list_resources()).resources)
                    print(f"new list  {count} resources", flush=True)


if __name__ == "__main__":
    try:
        anyio.run(main, sys.argv[1] if len(sys.argv) > 1 else "shared/brief/deal-brief")
    except KeyboardInterrupt:
        print("stopped")
