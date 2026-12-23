"""When a server has a question for the person: show it on the screen, and wait for y or n.

The AI model never sees this question, and nothing that it writes can answer it.
"""
import sys

import anyio
from mcp.types import ElicitRequestFormParams, ElicitResult

ONE_AT_A_TIME = anyio.Lock()  # several servers may ask in the same moment, but there's only one keyboard


def ask_for(server: str):
    """The function that the MCP client calls when `server` has a question."""

    async def ask_person(context, params) -> ElicitResult:
        fields = params.requested_schema.get("properties", {}) if isinstance(params, ElicitRequestFormParams) else {}
        if [field.get("type") for field in fields.values()] != ["boolean"]:
            print(f"  {server} asks for more than a yes or a no; we don't fill in forms", file=sys.stderr)
            return ElicitResult(action="cancel")
        if not sys.stdin.isatty():  # nobody is sitting here, so nobody can say yes
            print(f"  {server} has a question, but nobody is here to answer it", file=sys.stderr)
            return ElicitResult(action="cancel")
        # A server's text could contain signs that move the cursor and paint over our own words.
        question = "".join(sign if sign.isprintable() else " " for sign in params.message)
        async with ONE_AT_A_TIME:
            print(f"\n  {server} asks: {question}\n  y = yes, anything else = no: ", end="", flush=True)
            typed = await anyio.to_thread.run_sync(sys.stdin.readline)  # input() would ask on the error channel
        if typed.strip().lower() != "y":
            return ElicitResult(action="decline")
        return ElicitResult(action="accept", content={next(iter(fields)): True})

    return ask_person
