# Lab 66 stretch: questions that can wait

`scripts/approvals.py`:

```python
"""Ask now, answer later: the open questions wait in var/approvals/.

Run from the project folder:
  uv run python scripts/approvals.py ask quillon/finance/q3-summary halvenwick
  uv run python scripts/approvals.py list
  uv run python scripts/approvals.py yes 1     (or: no 1)
"""
import json
import sys
from pathlib import Path

import anyio
from mcp import MCPError
from mcp.types import CallToolResult, ElicitResult

from larkspur.client.connection import connect, load_server, result_text

WAITING = Path("var/approvals")


async def share(arguments: dict, **more) -> None:
    """Call the tool. If it answers with a question, put the question into a file instead of on the screen."""
    async with connect(load_server("larkspur-dataroom")) as dataroom:
        try:
            answer = await dataroom.session.call_tool("share_document", arguments, allow_input_required=True, **more)
        except MCPError as error:
            print(f"too late, or not the same question: {error}")
            return
    if isinstance(answer, CallToolResult):
        print(result_text(answer))
        return
    [(key, question)] = answer.input_requests.items()
    waiting = {
        "arguments": arguments, "question": question.params.message, "key": key, "state": answer.request_state,
    }
    WAITING.mkdir(parents=True, exist_ok=True)
    number = 1 + max((int(path.stem) for path in WAITING.glob("*.json")), default=0)
    (WAITING / f"{number}.json").write_text(json.dumps(waiting), encoding="utf-8")
    print(f"question {number} is waiting: {question.params.message}")


async def answer_it(number: str, yes: bool) -> None:
    path = WAITING / f"{int(number)}.json"
    waiting = json.loads(path.read_text(encoding="utf-8"))
    path.unlink()
    reply = ElicitResult(action="accept", content={"approve": True}) if yes else ElicitResult(action="decline")
    await share(waiting["arguments"], input_responses={waiting["key"]: reply}, request_state=waiting["state"])


match sys.argv[1:]:
    case ["ask", document, partner]:
        anyio.run(share, {"document": document, "partner": partner})
    case ["yes" | "no" as word, number]:
        anyio.run(answer_it, number, word == "yes")
    case _:
        for path in sorted(WAITING.glob("*.json")):
            print(f"{path.stem}: {json.loads(path.read_text(encoding='utf-8'))['question']}")
```

```bash
uv run python scripts/approvals.py ask quillon/finance/q3-summary halvenwick 2>/dev/null
uv run python scripts/approvals.py list
uv run python scripts/approvals.py yes 1 2>/dev/null
```

```text
question 1 is waiting: Send quillon/finance/q3-summary (90 words, version bd4fd862) to halvenwick? They keep it; you can't take it back.
1: Send quillon/finance/q3-summary (90 words, version bd4fd862) to halvenwick? They keep it; you can't take it back.
sent quillon/finance/q3-summary (version bd4fd862) to halvenwick
```

After ten minutes, the answer is `too late, or not the same question: Invalid or expired requestState`. Then ask again.

One limit is good to know: over the network, the sealed note belongs to the account that asked. Maren can't answer a question that Tobias's
sign-in has started. For that, the server would need a list of open questions of its own.
