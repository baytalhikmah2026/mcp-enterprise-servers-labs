# Lab 7 Stretch Challenge: solution

Goal: hidden files (a name starting with a dot, such as `quillon/finance/.draft-q4.md`, or anything
inside a hidden folder) never become resources and never appear in `list_documents`.

1. Add a small helper next to `document_id` in `src/larkspur/servers/dataroom.py`:

```python
def is_hidden(room: Path, path: Path) -> bool:
    """True for a file whose name, or any folder above it inside the room, starts with a dot."""
    return any(part.startswith(".") for part in path.relative_to(room).parts)
```

2. Skip hidden files in the resource loop, as the loop's first line:

```python
    for found in sorted(room.rglob("*.md")):
        if is_hidden(room, found):
            continue
        doc = document_id(room, found)
```

`list_documents` needs no change: it lists only the documents the loop served.

Try it:

```bash
echo "# Draft, not for analysts" > dataroom/quillon/finance/.draft-q4.md
uv run python scripts/discover.py 2>/dev/null | grep -c '^resource'
rm dataroom/quillon/finance/.draft-q4.md
```

The count stays at `5`. Why it matters: editors and tools leave hidden files behind (drafts, backups,
lock files). Leaving them out is a small allow-list decision: only documents meant for the room are served.
