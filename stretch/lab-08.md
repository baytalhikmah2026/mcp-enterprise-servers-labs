# Lab 8 Stretch Challenge: solution

Goal: a third report, `count_tables`, that says how many tables a document has, for example `1 table(s)`.

1. Add it to the allow-list `REPORTS` in `src/larkspur/servers/dataroom.py`. A Markdown table has one
   separator line under its header, such as `|---|---|`, so we count those:

```python
REPORTS = {
    "word_count": lambda text: f"{len(text.split())} words",
    "list_sections": lambda text: "\n".join(re.findall(r"^#{1,3} (.+)$", text, re.MULTILINE)),
    "count_tables": lambda text: f"{len(re.findall(r'^\|[-:| ]+\|$', text, re.MULTILINE))} table(s)",
}
```

2. Add the name to the tool's list of allowed values, so clients (and models) can see it:

```python
    def document_stats(report: Literal["word_count", "list_sections", "count_tables"], document: str) -> str:
```

3. Try it:

```bash
npx --yes @modelcontextprotocol/inspector@2.20.0 --cli --config infra/mcp/mcp.json --server larkspur-dataroom --method tools/call --tool-name document_stats --tool-arg report=count_tables --tool-arg document=shared/brief/deal-brief --format json -q
```

The answer's `structuredContent` is `{"result": "1 table(s)"}`.

Why both places: `REPORTS` is what the server will run, and the `Literal` is what it tells the world
(the `enum` in the tool's input schema). If you add only the function, the argument check refuses
`count_tables` before your code runs; if you add only the name, the server would fail with a KeyError.
Keeping one list for both (for example `Literal[tuple(REPORTS)]`) is a nice next step.
