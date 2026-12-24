# Lab 89, Stretch Challenge: the guard remembers the mosaic

In `src/larkspur/servers/research.py`, a memory goes below the line with `store, outgoing = ...`:

```python
    seen: set[str] = set()  # unknown words that somebody has allowed since this server started
```

The end of `may_it_leave` becomes:

```python
        before = f"Already sent today: {', '.join(sorted(seen))}. " if len(seen) >= 3 else ""
        return Elicit(f"{before}Send this search to arXiv, where strangers can read it: {words!r}?", Yes)
```

And in `find_papers`, right below the check whether somebody has said yes:

```python
        seen.update(word for word in words.lower().split() if word not in outgoing.public)
```

**Why only after the yes?** What nobody has allowed was never sent, so it isn't a piece of the mosaic. And there's a second reason: if the
question itself changed the memory, its own words would be different the next time, and the SDK would throw the answer away and ask again.
**What does this not see?** Tomorrow's searches, and those of a colleague. If you want to be thorough, keep the memory in Valkey, per project
and for a week, and have a person clear it.
