# Lab 73, Stretch Challenge: how many big customers in common?

**`src/larkspur/servers/sealed_desk.py`**: the limit goes below `TOO_FEW`:

```python
LARGE = 10_000  # euros, at each of the two companies
```

A small function below `compare`:

```python
def large_in_common(quillon: dict[str, float], halvenwick: dict[str, float]) -> int | None:
    large = [one for one in quillon.keys() & halvenwick.keys() if min(quillon[one], halvenwick[one]) > LARGE]
    return len(large) if len(large) >= TOO_FEW else None
```

And the tool, below `shared_customers`:

```python
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def large_shared_customers() -> int | None:
        """How many customers buy from both companies for more than 10,000 euros each. Empty: too few to say."""
        lists = [sales_by_customer(await lake.fetch("blobs", LIST.format(company=one))) for one in ("quillon", "halvenwick")]
        return large_in_common(*lists)
```

**`policies/data.json`**: at the end of `"tools"`:

```json
    "large_shared_customers": "advisors"
```

**`tests/test_sealed_desk.py`** (add `large_in_common` to the import):

```python
def test_large_customers_need_company():
    big = {f"C-{n}": 20_000.0 for n in range(3)}
    assert large_in_common(big, big) == 3
    assert large_in_common(big, big | {"C-0": 5.0}) is None  # only two are left
```

Then the usual way. The new program needs a new yes:

```bash
scripts/policy.sh reload
uv run pytest -q
docker compose -f infra/compose/compose.yaml --profile lake build blobs
docker compose -f infra/compose/compose.yaml --profile sealed build sealed-desk
docker compose -f infra/compose/compose.yaml --profile sealed up -d --wait sealed-desk
scripts/attest.sh manifest
scripts/attest.sh prove larkspur-sealed-desk var/attestation/sealed-desk.manifest
```

`NO: the chip has seen another program`. Good! Nobody has agreed to this one yet. You have read the change, so:

```bash
uv run python scripts/attest.py learn larkspur-sealed-desk var/attestation/sealed-desk.manifest
scripts/attest.sh prove larkspur-sealed-desk var/attestation/sealed-desk.manifest
uv run python scripts/call_tool.py --login --server larkspur-sealed-desk-http --purpose antitrust-review large_shared_customers 2>/dev/null
```

The answer should be 4: of the five customers in common, one buys less than 10,000 euros at Halvenwick. Who it is, the machine keeps to itself.
