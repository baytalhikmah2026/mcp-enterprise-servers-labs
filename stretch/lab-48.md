# Lab 48 stretch: on hold

Sometimes a law says "keep it". `compliance/holds.toml` lists those people by number, with the reason and an end date:

```toml
[[holds]]
person = "P-b40e"
because = "claim about the refund, Art. 17(3)(e)"
until = 2027-06-30
```

In `src/larkspur/erasure.py`, below `plain`, and with `import tomllib` and `from datetime import UTC, date, datetime` at
the top:

```python
def on_hold(folder: Path, person: str) -> str:
    """Why this person's data must stay for now, or "" if nothing speaks against forgetting."""
    path = folder / "holds.toml"
    holds = tomllib.loads(path.read_text(encoding="utf-8"))["holds"] if path.exists() else []
    for hold in holds:
        if hold["person"] == person and date.today() <= hold["until"]:
            return f"on hold until {hold['until']}: {hold['because']}"
    return ""
```

In `scripts/forget.py`, add `on_hold` to the import from `larkspur.erasure`, and make this the first thing in the loop:

```python
    if reason := on_hold(settings.compliance_dir, person):
        sys.exit(f"Not now: {reason}")
```

And in `tests/test_erasure.py`:

```python
@pytest.mark.parametrize("until, kept", [("2999-01-01", True), ("2020-01-01", False)])
def test_a_hold_stops_it_and_ends_by_itself(settings, until, kept):
    from larkspur.erasure import on_hold

    text = f'[[holds]]\nperson = "P-b40e"\nbecause = "a claim"\nuntil = {until}\n'
    (settings.compliance_dir / "holds.toml").write_text(text)
    assert bool(on_hold(settings.compliance_dir, "P-b40e")) is kept
    assert on_hold(settings.compliance_dir, "P-3f9a") == ""
```

A hold needs an end. One without a date would become a way to never forget anybody.
