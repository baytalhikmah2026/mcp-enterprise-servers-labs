# Lab 78, Stretch Challenge: a look into the cellar

```bash
uv run --with "memray==1.21.0" memray run --native --force -o var/profiles/deep.bin scripts/memory_watch.py --calls 300
uv run --with "memray==1.21.0" memray table --leaks --force -o var/profiles/deep.html var/profiles/deep.bin
```

Open `var/profiles/deep.html` and sort by size, the biggest first. "Leaks" is a strong word here: the list shows everything that was
still there when the program ended. This is what we saw, 75 MB in all:

| Who | About | Leak or needed? |
|---|---|---|
| Python's own import (`_compile_bytecode`) | 21 MB | needed: the program text of all modules that we use |
| `dataclasses`, `abc` and friends | 7 MB | needed: they build classes, once, at the start |
| pydantic (`create_schema_validator`, `complete_model_class`) | 4 MB | needed: a checker for each form, written in Rust, once |

Not a single big line belongs to our own code. The biggest of ours is `first_heading` with 1 MB: it has read each document once.

**How can you tell "needed" from "leak"?** Not from the size, but from a second run. Take `--calls 600` instead of 300. What's needed stays
the same. What leaks doubles.

**So how would the data room get smaller?** Only by loading less. If a server doesn't need a package, it shouldn't import it. That helps
once, at the start. A leak hurts again with every call, so it always goes first.
