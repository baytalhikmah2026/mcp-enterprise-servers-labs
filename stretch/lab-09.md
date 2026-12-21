# Lab 9 Stretch Challenge: solution

Goal: `uv run larkspur-agent --verbose "..."` also shows the start of what each tool returned,
so you can see what the model read before it answered.

1. Give `run_agent` a `verbose` switch (last parameter, off by default):

```python
async def run_agent(
    question: str, settings: Settings | None = None, server: StdioServerParameters = SERVER, verbose: bool = False
) -> str:
```

2. After the tool's text is ready (just before it is appended to `messages`), print its start:

```python
                if verbose:
                    preview = text[:120].replace("\n", " ")
                    print(f"          -> {preview}...")
                messages.append({"role": "tool", "tool_name": name, "content": text})
```

3. Add the option in `main()` and pass it on:

```python
    parser.add_argument("question")
    parser.add_argument("--verbose", action="store_true", help="show the start of each tool result")
    args = parser.parse_args()
    answer = anyio.run(run_agent, args.question, None, SERVER, args.verbose)
```

`anyio.run` passes extra arguments by position, so `None` and `SERVER` fill `settings` and `server`.

Try it:

```bash
uv run larkspur-agent --verbose "How many words long is the Project Larkspur deal brief?" 2>/dev/null
```

```text
  step 1: document_stats {"document": "shared/brief/deal-brief", "report": "word_count"}
          -> 111 words...

The Project Larkspur deal brief is 111 words long.
```

The order of the arguments inside `{...}` can vary from run to run; it makes no difference.
