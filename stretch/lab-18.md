# Lab 18 Stretch Challenge: solution

Goal: `scripts/discover.py` marks retired tools and names their replacement.

Replace the line that prints a tool:

```python
            old = (tool.meta or {}).get("com.orrinmoor/deprecated")
            if old:
                print(f"OLD TOOL  {tool.name}: use {old['replacement']} before version {old['removal']}")
            else:
                print(f"tool      {tool.name}: {tool.description}")
```

Try it:

```bash
uv run python scripts/discover.py 2>/dev/null | grep OLD
```

```text
OLD TOOL  document_stats: use document_stats_v2 before version 0.3.0
```

`tool.meta or {}` covers tools without any labels, where `meta` is `None`.
