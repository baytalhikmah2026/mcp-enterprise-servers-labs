# Lab 95, Stretch Challenge: look at the photo every morning

## 1. A small option

In `scripts/baseline.py`, at the start of `main()`:

```python
if "--files" in sys.argv:  # only our own files: that works while everything's still asleep
    before = json.loads(PAGE.read_text(encoding="utf-8"))["files"]
    changed = differences({"files": before}, {"files": {place: fingerprint(place) for place in PLACES}})
    print("\n".join(["Different from the baseline:", *changed]) if changed else "The house is as it was on the photo.")
    return
```

There's no `sys.exit(1)` here. While you're building, a difference is normal, and the building should still open.

## 2. One line in the morning

At the end of `scripts/open_up.sh`:

```bash
[ ! -f compliance/baseline.json ] || uv run python scripts/baseline.py --files
```

## 3. Try it

```bash
echo "# hello" >>policies/access.rego
scripts/open_up.sh | tail -2
git checkout policies/access.rego
```

```text
Different from the baseline:
files: policies  was ..., is ...
```

## Worth a thought

If this line says "different" every day, soon nobody will read it any more. So take a new photo after every change that you *wanted*, best in the same commit. Then a difference means something again.
