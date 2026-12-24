# Lab 79, Stretch Challenge: what does a tool cost?

**`scripts/tool_tax.py`**:

```python
"""How much later does the first word come for each tool that the model gets to see?

Run from the project folder:  uv run python scripts/tool_tax.py
"""
from itertools import count

import anyio

from larkspur.client.agent import to_ollama_tools
from larkspur.client.catalog import open_catalog
from larkspur.llm import get_llm
from larkspur.perf.stopwatch import percentile
from larkspur.perf.ttft import first_word
from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings

number = count(1)


async def main() -> None:
    settings = Settings()
    llm, model = get_llm(settings), settings.chat_model
    async with open_catalog({"dataroom": build_server(settings)}, settings) as team:
        tools = to_ollama_tools(list(team.entries.values()))
    for how_many in (0, 3, len(tools)):
        waits = []
        for _ in range(3):
            chosen = [dict(tool, function=dict(tool["function"])) for tool in tools[:how_many]]
            if chosen:  # one new word at the very beginning, so that nothing is remembered
                chosen[0]["function"]["description"] = f"({next(number)}) {chosen[0]['function']['description']}"
            messages = [{"role": "user", "content": f"Question {next(number)}: say hello."}]
            waits.append((await first_word(llm, model, messages, tools=chosen or None)).first)
        print(f"{how_many:3} tools: first word after {percentile(waits, 50):5.1f} s")


anyio.run(main)
```

Subtract the first line from the last one, divide by the number of tools, and you've got your answer. Every tool has a name, a description and a list of its arguments, and the model reads all of that before it says a single word.

There are two ways out, and you've built both already:

- **Fewer tools:** `LARKSPUR_AGENT_TOOLS` (Lab 14) or the router (Lab 63), so that the model only sees what fits the question.
- **The same tools in the same order.** Then the model reads them once and remembers them, just like the documents. A list that comes in a different order every time costs the full price every time.
