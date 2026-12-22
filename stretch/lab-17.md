# Lab 17 Stretch Challenge: solution

Goal: a tool that doesn't answer in time gets a second try, with twice the patience.

In `src/larkspur/client/agent.py`, replace the body of `call_tool`:

```python
    for patience in (seconds, seconds * 2):  # a second try gets twice as long
        try:
            result = await mcp.call_tool(name, arguments, read_timeout_seconds=patience)
        except RequestTimeoutError:
            print(f"          {name}: no answer within {patience:g} seconds")
            continue
        return result_text(result), not result.is_error
    return f"{name} did not answer, even on a second try. Tell the user so in one sentence.", False
```

Try it:

```bash
LARKSPUR_TOOL_TIMEOUT_SECONDS=1 uv run larkspur-agent --tools index_room \
  "Index the data room and tell me how many words it holds." 2>/dev/null
```

```text
  step 1: index_room {}
          index_room: no answer within 1 seconds
          index_room: no answer within 2 seconds
  step 1: refused: index_room did not answer, even on a second try. Tell the user so in one sentence.

The data room's index did not provide a response, and I was unable to retrieve the word count.
```

This is fine for tools that read. For a tool that writes, the first call may have worked although no answer came back, and a second one would do it twice. To be careful, retry only when the tool's `read_only_hint` is true.
