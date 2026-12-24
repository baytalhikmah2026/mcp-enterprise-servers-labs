# Lab 81, Stretch Challenge: what would the market pay for Halvenwick?

In `src/larkspur/servers/market_wire.py`, `Annotated` (from `typing`) joins the imports, and a new form goes below `Multiples`:

```python
class Value(BaseModel):
    """A rough comparison, not an offer."""

    millions: Exact
    currency: str
    times_revenue: Exact
    warning: str = Field(description="empty, or what to be careful about")
```

The tool goes below `peer_multiples`:

```python
    @mcp.tool(annotations=READ_ONLY)
    async def value_like_peers(
        revenue: Annotated[
            str, Field(pattern=r"^\d{1,7}(\.\d{1,2})?$", description="yearly revenue in millions of USD, for example 995.6")
        ],
    ) -> Value:
        """What a company with this revenue would be worth if the market paid as much as for its peers."""
        found = await peer_multiples()
        value = (Decimal(revenue) * found.middle).quantize(Decimal("0.1"), ROUND_HALF_EVEN)
        old = [peer.symbol for peer in found.peers if peer.stale]
        warning = f"old prices: {', '.join(old)}" if old else ""
        return Value(millions=value, currency="USD", times_revenue=found.middle, warning=warning)
```

And in `policies/data.json`, `"value_like_peers": "advisors"` joins the tools. Prices are public, but what *we* make of them is our own business.
Then `scripts/policy.sh reload`.

```bash
uv run python scripts/call_tool.py --server larkspur-market-wire value_like_peers revenue=995.6
```

The pattern does the work with `995,6` and `-5`: neither fits, so the call is turned away before our code runs.

**What would you tell Maren about this number?** That it's a first glance. The peers have different debts, different growth and different
risks, and one of our two companies has just had a recall. A multiple starts a conversation. It doesn't end one.
