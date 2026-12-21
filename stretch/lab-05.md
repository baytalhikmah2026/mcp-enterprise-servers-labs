# Lab 5 Stretch Challenge: solution

Goal: a second tool, `room_status`, that answers with one line such as
`5 documents from 3 companies: halvenwick, quillon, shared`.

Add it inside `build_server()` in `src/larkspur/servers/dataroom.py`, after `list_documents`:

```python
    @mcp.tool()
    def room_status() -> str:
        """Say how many documents the data room holds and from which companies."""
        documents = list(room.rglob("*.md"))
        companies = sorted({p.relative_to(room).parts[0] for p in documents})
        return f"{len(documents)} documents from {len(companies)} companies: {', '.join(companies)}"
```

Call it by hand. Make a file `scripts/wire/status.jsonl` with the discover line from
`scripts/wire/hello.jsonl` and a `tools/call` line whose `"name"` is `"room_status"`, then:

```bash
(cat scripts/wire/status.jsonl; sleep 10) | uv run larkspur-dataroom 2>/dev/null | uv run python -m json.tool --json-lines
```

The second reply's `structuredContent` reads:

```json
{
  "result": "5 documents from 3 companies: halvenwick, quillon, shared"
}
```

Why it works: every function decorated with `@mcp.tool()` inside `build_server()` becomes a tool;
its name is the function name, its description is the docstring, and a `-> str` return value
travels both as text content and as `structuredContent` with the key `result`.
