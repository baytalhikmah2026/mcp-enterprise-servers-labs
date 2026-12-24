# Lab 85, Stretch Challenge: a proposal to sign

In `src/larkspur/servers/inventory.py`, `import math` joins the imports, and a new form goes below `Level`:

```python
class Proposal(BaseModel):
    """What should be ordered, and why. Nobody has ordered anything yet."""

    item: str
    pieces: int
    because: str
```

The tool goes below `stock_levels`:

```python
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def propose_reorder(item: Item) -> Proposal:
        """How many pieces should be ordered, so that they last for 60 days after the delivery? A proposal, not an order."""
        async with warehouse():
            level = next(Level(**row) for row in await store.levels() if row["item"] == item)
        until_then = level.a_day * level.lead_days
        pieces = max(0, math.ceil(level.a_day * 60 + until_then - level.free))
        because = (
            f"{level.a_day} a day for 60 days, plus {until_then} until the delivery arrives, minus {level.free} that are free"
        )
        return Proposal(item=item, pieces=pieces, because=because)
```

In `policies/data.json`, one line under `"tools"` and one under `"touches"`:

```json
    "propose_reorder": "plant people",
```

```json
    "propose_reorder": "stock://levels/all",
```

For the infusion pumps, with 100 of them free: 6 a day for 60 days are 360, plus 126 until the delivery, minus 100. So **386**.

**Why does the tool give a reason?** Because a person signs it. A number without a calculation is only a feeling again, even if it comes from a computer.
