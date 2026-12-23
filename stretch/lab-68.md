# Lab 68 stretch: go on after a stop

All in `src/larkspur/client/planner.py`. `carry_out` gets one more argument at the end of its first line, a file:

```python
async def carry_out(
    plan: Plan, team: Catalog, settings: Settings, run_id: str, notes: Path | None = None
) -> dict[str, Any]:
```

Its first line reads what's already done:

```python
    answers: dict[str, Any] = json.loads(notes.read_text(encoding="utf-8")) if notes and notes.exists() else {}
    for step in plan.steps:
        if step.id in answers:
            print(f"  {step.id}  done earlier")
            continue
```

And after each step, below `answers[step.id] = ...`, still inside the loop:

```python
        if notes:
            notes.parent.mkdir(parents=True, exist_ok=True)
            notes.write_text(json.dumps(answers, ensure_ascii=False, default=str), encoding="utf-8")
```

In `main_async`, for a plan from a file:

```python
                notes = Path("var/plans") / file.name
                answers = await carry_out(plan, team, settings, run_id, notes)
                notes.unlink()  # finished: nothing to go on with
```

Two things to think about. The notes hold real answers, so they belong in `var/`, which Git ignores. And if you change the plan between two runs, the old answers don't fit any more. A careful version writes a hash of the plan into the notes and starts again when it differs.
