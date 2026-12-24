# Lab 83, Stretch Challenge: is it still the same file?

In `src/larkspur/servers/contracts.py`, `import hashlib` and `import hmac` join the imports. The tool goes below `find_clause`:

```python
    @mcp.tool(annotations=READ_ONLY)
    async def check_evidence(
        contract: Contract, sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$", description="the fingerprint of the quote")]
    ) -> bool:
        """Is the contract in the store still the very file that this fingerprint was taken from?"""
        try:
            card = await store.look(caller_side(settings), contract)
        except NoSuchFile:
            raise ToolError(f"there is no contract {contract}") from None
        if card.size > settings.max_file_bytes:
            raise ToolError(f"{contract} is too large to check here")
        now = hashlib.sha256(await store.read(card, 0, card.size)).hexdigest()
        return hmac.compare_digest(now, sha256)
```

In `policies/data.json`, one line under `"tools"`, and one under `"touches"`:

```json
    "check_evidence": "everyone",
```

```json
    "check_evidence": "s3://deal-files/{contract}",
```

Don't forget the second one! Without it, the judge doesn't know that this tool opens a place, and wouldn't check who may.

**What can a fingerprint not tell you?** Whether the contract was *true* when it came in. It only shows that nobody has changed it since then. For the time before that, you need the people who signed it.
