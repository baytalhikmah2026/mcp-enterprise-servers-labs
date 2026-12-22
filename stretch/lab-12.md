# Lab 12 Stretch Challenge: solution

Goal: suggestions for the `framework` argument of the compliance review.

1. In `src/larkspur/servers/catalogue.py`, import the list of frameworks as well:

```python
from larkspur.servers.prompts import COMPANIES, FRAMEWORKS
```

2. Give the prompt's suggestions a second entry:

```python
"document": sorted(documents), "framework": list(FRAMEWORKS)}
```

3. In `scripts/complete.py`, ask for it below the line about the review's `document`:

```python
        await show(REVIEW, "framework", "")
```

Try it:

```bash
uv run python scripts/complete.py 2>/dev/null | tail -1
```

```text
framework typed ''    chosen {} -> ['gdpr', 'eu-ai-act', 'dora']
```

`list(FRAMEWORKS)` takes the names from the same place the prompt checks them against, so the two can't disagree.
