# Lab 16 Stretch Challenge: solution

Goal: an optional `document` for `search_documents`.

In `src/larkspur/servers/dataroom.py`, one more parameter after `cursor`:

```python
        document: Annotated[DocumentName | None, Field(description="search only this document")] = None,
```

And a shorter list to look through:

```python
        hits = find_lines(query, [document] if document else served, open_document)
```

Try it:

```bash
call() { npx --yes @modelcontextprotocol/inspector@2.20.0 --cli --config infra/mcp/mcp.json --server larkspur-dataroom --format json -q --method tools/call "$@"; }
call --tool-name search_documents --tool-arg query=recall --tool-arg document=halvenwick/plants/maintenance-log 2>/dev/null | grep -o '"total":[0-9]*'
```

```text
"total":1
```

An unknown document is refused with the usual message, because the search opens it with `open_document`. An optional parameter breaks no existing caller.
