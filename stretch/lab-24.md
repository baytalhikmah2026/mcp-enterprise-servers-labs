# Lab 24 stretch: a tool that says who you are

In `src/larkspur/servers/dataroom.py`, add `import time` at the top, add `caller` to the import from
`larkspur.security.auth`, and put this tool above `register_prompts(mcp, served)`:

```python
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    def who_am_i() -> str:
        """Who the data room thinks is calling, and what that caller may do."""
        who = caller()
        if who is None:
            return "you, on this computer (stdio, no token)"
        left = who.expires_at - int(time.time())
        return f"{who.client_id}, allowed: {', '.join(who.scopes)}, for another {left} seconds"
```

The tool reads only the token that was already checked, and it never returns the token itself. That matters:
whatever a tool returns ends up in front of the model, and perhaps in a log.
