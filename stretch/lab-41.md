# Lab 41 stretch: writing needs a fresh sign-in

In `src/larkspur/settings.py`, below `calls_per_minute`:

```python
    fresh_seconds: int = 60  # writing needs a token that is younger than this
```

In `src/larkspur/security/gate.py`, `complaint` gets the request as well:

```python
            if reason := self.complaint(ctx, who):
```

```python
    def complaint(self, ctx: ServerRequestContext, who: CallerContext) -> str | None:
```

and one more question, before its last line:

```python
        tool = (ctx.params or {}).get("name") if ctx.method == "tools/call" else None
        if tool == "write_note" and who.token_age > self.settings.fresh_seconds:
            return "writing needs a fresh sign-in; sign in again and repeat it"
```

And in `tests/test_gate.py`:

```python
@pytest.mark.parametrize("age, refused", [(10, False), (120, True)], ids=["fresh", "two minutes old"])
def test_writing_needs_a_fresh_token(front, settings, age, refused):
    now = int(time.time())
    old = token(settings, scope="dataroom:read dataroom:write", iat=now - age, exp=now + 100)
    note = {"name": "first-look", "text": "Cash is fine."}
    answer = call_tool(front, "write_note", note, token=old, **OUR_COMPUTER).json()["result"]
    assert answer["isError"] == refused
```

with `import time` at the top. Reading still works with the older token. Banks do the same: you can look at your
balance for a while, and for a transfer you confirm once more. The name for it is *step-up authentication*.
