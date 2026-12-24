# Lab 98, Stretch Challenge: footnotes for people

## 1. The table

In `scripts/evidence.py`, above `main`:

```python
def table(notes: dict[str, Any]) -> str:
    """The same proofs, for people who don't like JSON."""
    where = {one["question"]: one for one in notes["proofs"]}
    rows = ["| Fact | Value | How | Logbook | Hash |", "|---|---|---|---|---|"]
    for fact in notes["facts"]:
        ones = [where[name] for name in fact["sources"]]
        lines = "<br>".join(f"{one['tool'].split('__')[0]}, line {one['server_line']}" for one in ones)
        hashes = "<br>".join(f"`{one['server_hash'][:8]}`" for one in ones)
        rows.append(f"| {fact['name']} | {fact['value']} {fact['unit']} | {fact['how']} | {lines} | {hashes} |")
    return "\n".join([f"# The footnotes of run {notes['run_id']}", "", *rows, ""])
```

## 2. The option

In `main`, one line for the parser, and the arguments are kept in a variable, because there are two of them now:

```python
    parser.add_argument("--page", action="store_true", help="also as a table for people")
    args = parser.parse_args()
    wanted = args.run
```

And right after `evidence.json` has been written:

```python
    if args.page:
        (FOLDER / "evidence.md").write_text(table(notes), encoding="utf-8")
```

## 3. Try it on a person

```bash
uv run python scripts/evidence.py --page | tail -1
```

Give somebody the page, and ask: "In which line of which book does it say who looked up the recall?" The stdio servers write into the books that end in `-local`, so one more sentence at the top of the page about that would be a kindness.
