"""Ask the data room for suggestions, the way an app does while its user is typing.

Run from the project folder:  uv run python scripts/complete.py
"""
import anyio
from mcp import Client, StdioServerParameters
from mcp.types import PromptReference, ResourceTemplateReference

SERVER = StdioServerParameters(command="uv", args=["run", "larkspur-dataroom"])
ADDRESS = ResourceTemplateReference(uri="dataroom://{company}/{section}/{doc}{?version}")
REVIEW = PromptReference(name="compliance_review")


async def main() -> None:
    async with Client(SERVER) as client:

        async def show(ref, name: str, typed: str, **chosen: str) -> None:
            result = await client.complete(
                ref=ref, argument={"name": name, "value": typed}, context_arguments=chosen
            )
            print(f"{name:<9} typed {typed!r:<5} chosen {chosen} -> {result.completion.values}")

        await show(ADDRESS, "company", "")
        await show(ADDRESS, "section", "", company="quillon")
        await show(ADDRESS, "doc", "q", company="quillon", section="finance")
        await show(REVIEW, "document", "sh")


if __name__ == "__main__":
    anyio.run(main)
