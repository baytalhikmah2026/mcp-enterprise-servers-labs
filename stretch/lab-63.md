# Lab 63 stretch: nobody knew, so we write it down

In `src/larkspur/client/router.py`, one import and one more path at the top:

```python
from larkspur.security.redact import by_pattern

UNANSWERED = Path("var/unanswered.txt")
```

And `choose` becomes:

```python
    async def choose(self, question: str) -> Route:
        route = self.decide(await self.score(question))
        if not route.servers:
            with UNANSWERED.open("a", encoding="utf-8") as file:
                file.write(by_pattern(question, "hide") + "\n")
        return route
```

```bash
uv run larkspur-route "Who won the football match yesterday?" 2>/dev/null | tail -1
uv run larkspur-route "Who won the football match yesterday?" 2>/dev/null | tail -1
sort var/unanswered.txt | uniq -c | sort -rn
```

```text
nobody on the team knows about this
nobody on the team knows about this
      2 Who won the football match yesterday?
```

Look into this file once a week. If the same kind of question turns up again and again, a card needs a better example, or your team needs
another server.
