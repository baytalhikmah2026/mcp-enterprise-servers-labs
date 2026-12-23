# Lab 61 stretch: documents belong on the list, too

In `src/larkspur/client/catalog.py`, one more import:

```python
from collections import Counter
```

And in `show`, below the loop that prints the tools, still inside `for name in catalog.clients:`:

```python
            things = (await catalog.clients[name].list_resources()).resources
            for scheme, number in Counter(str(thing.uri).split("://")[0] for thing in things).items():
                print(f"  things  {scheme}://  {number}")
```

```bash
uv run larkspur-catalog 2>/dev/null | grep things
```

```text
  things  dataroom://  7
  things  compliance://  1
  things  finance://  1
```

The graph server has none, and that's fine. Every server offers what suits it.

Did you notice that each server has its own first part? `dataroom://` can only be the data room, `finance://` only the finance server.
So the address alone tells us whom to ask. We'll use that in Lab 65.
