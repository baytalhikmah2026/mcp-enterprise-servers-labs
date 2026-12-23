# Lab 67 stretch: a budget for the desk

In `src/larkspur/servers/numbers_desk.py`, import the counter:

```python
from collections import Counter
```

In `build_server`, above the tool:

```python
    asked: Counter[str] = Counter()  # how often each question of a person has already sent the lead to us
```

And in the tool, below the line that starts with `who, steps =`:

```python
        asked[who.run_id or who.user] += 1
        if asked[who.run_id or who.user] > 3:
            raise ToolError("you've had three answers for this question already; work with those")
```

`tests/test_budget.py`:

```python
import pytest
from mcp import Client
from test_agent import says
from test_numbers_desk import desk

from larkspur.middleware import RUN_ID


@pytest.mark.anyio
async def test_three_answers_per_question(settings):
    server, _ = desk(settings, *[says("Seven.")] * 5)
    async with Client(server) as client:
        answers = [
            await client.call_tool("ask_numbers_desk", {"question": "How many?"}, meta={RUN_ID: run})
            for run in ("one", "one", "one", "one", "two")
        ]
    assert [answer.is_error for answer in answers] == [False, False, False, True, False]
```

The run number is a claim by the caller. A caller who wants to cheat sends a new number every time, and gets a new budget. Against
mistakes, this counter is fine. Against people with bad intentions, there's the limit per account from Lab 26.
