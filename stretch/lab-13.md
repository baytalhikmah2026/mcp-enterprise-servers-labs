# Lab 13 Stretch Challenge: solution

Goal: `key_figures` also returns the operating margin, worked out by the server.

1. In `src/larkspur/schemas.py`, import one more name:

```python
from pydantic import BaseModel, Field, computed_field
```

2. Add this at the end of the class `KeyFigures`:

```python
    @computed_field(description="operating profit as a percentage of revenue in Q3")
    @property
    def margin_percent(self) -> float:
        q3 = {figure.item: figure.q3 for figure in self.figures}
        return round(q3["Operating profit"] / q3["Revenue"] * 100, 1)
```

Try it:

```bash
npx --yes @modelcontextprotocol/inspector@2.20.0 --cli --config infra/mcp/mcp.json --server larkspur-dataroom \
  --format json -q --method tools/call --tool-name key_figures --tool-arg company=quillon 2>/dev/null | grep -o '"margin_percent":[0-9.]*'
```

```text
"margin_percent":11.9
```

Check it by hand: 21.7 divided by 182.4 is 0.119, so 11.9 %. A computed field shows up in the tool's output schema too, so clients know to expect it.
