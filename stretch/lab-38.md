# Lab 38 stretch: one more box on the form

The research library from Lab 34 joins the overview, with the topic `research`.

In `src/larkspur/overview.py`, a box needs four things. The topic:

```python
Topic = Literal["cash", "revenue", "batches", "files", "suppliers", "research"]
```

A question for the sources, in `Sources`:

```python
    async def research(self, side: str, company: str) -> list[str]: ...
```

A field on `Company`:

```python
    @strawberry.field
    async def research(self, info: Info[Order]) -> list[str] | None:
        return await info.context.sources.research(info.context.side, self.name)
```

And the prepared piece, in `FRAGMENTS`:

```python
    "research": "research",
```

In `src/larkspur/servers/overview.py`, `OurStores` answers it. The titles are enough for an overview, so no model and no
vectors are needed. With `from pathlib import Path` and `from larkspur.stores.vectors import visible` at the top:

```python
    async def research(self, side: str, company: str) -> list[str]:
        if company not in visible(side):
            return []
        folder = Path("ip-library") / company
        return [path.read_text(encoding="utf-8").splitlines()[0].removeprefix("# ") for path in sorted(folder.glob("*.md"))]
```

The tool itself didn't change. Its description did, because the list of topics is part of the type.
