# Lab 11 Stretch Challenge: solution

Goal: a third prompt, `risk_scan`, that asks for the biggest risks at one company, each with the sentence it comes from.

Add it at the end of `register_prompts()` in `src/larkspur/servers/prompts.py`:

```python
    @mcp.prompt(title="Risk scan")
    def risk_scan(
        company: Annotated[str, Field(description="quillon or halvenwick")],
    ) -> list[UserMessage]:
        """The three biggest risks at one company, each with the sentence it comes from."""
        one_of("company", company, COMPANIES)
        its_documents = ", ".join(name for name in documents if name.startswith(f"{company}/"))
        return [
            UserMessage(
                f"First call read_document for each of these documents, and wait for their text: {its_documents}. "
                "Then list up to three risks for a buyer, one line each: the risk, then the exact words it comes from. "
                "Do not save a note. If the documents show no risk, say so."
            )
        ]
```

Try it:

```bash
npx --yes @modelcontextprotocol/inspector@2.20.0 --cli --config infra/mcp/mcp.json --server larkspur-dataroom \
  --format json -q --method prompts/get --prompt-name risk_scan --prompt-args company=halvenwick 2>/dev/null | grep -o 'First call read_document[^.]*'
```

```text
First call read_document for each of these documents, and wait for their text: halvenwick/finance/q3-summary, halvenwick/plants/plant-overview
```

You can hand it to the agent too, with `--prompt risk_scan --arg company=halvenwick`. "What are the risks?" is a much
harder question than "what was the revenue?", and a small model may ramble or quote from memory. Look up each quoted
sentence in the documents: a quote that isn't there is no evidence.
