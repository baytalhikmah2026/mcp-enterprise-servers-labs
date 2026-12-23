# Lab 69 stretch: a new secret, and nobody misses a ring

The code can do it already: `secrets_of` reads a list, `headers_for` signs with every secret in it, and `check` is happy with any of them. What's missing is a safe order.

`scripts/change_secret.py`:

```python
"""Change the deal desk's secret in two steps.

Run:  uv run python scripts/change_secret.py begin      the new secret joins the old one
      uv run python scripts/change_secret.py finish     only the new one stays
"""
import base64
import secrets
import sys
from pathlib import Path

NAME = "LARKSPUR_DEAL_DESK_SECRET="
file = Path.home() / ".config/larkspur/larkspur.env"
lines = file.read_text(encoding="utf-8").splitlines()
place = next(number for number, line in enumerate(lines) if line.startswith(NAME))
known = lines[place].removeprefix(NAME).split()

if sys.argv[1:] == ["begin"] and len(known) == 1:
    known.insert(0, "whsec_" + base64.b64encode(secrets.token_bytes(32)).decode())
elif sys.argv[1:] == ["finish"] and len(known) == 2:
    known.pop()
else:
    raise SystemExit(f"There are {len(known)} secrets right now. First 'begin', later 'finish'.")
lines[place] = NAME + " ".join(known)
file.write_text("\n".join(lines) + "\n", encoding="utf-8")  # the file's rights stay as they are
print(f"Now there are {len(known)}. Restart both sides, in any order.")
```

The order:

1. `begin`, then restart the desk and the data room, one after the other. While only one of them knows the new secret, the old one still fits on both sides.
2. Wait until everything that was on its way has arrived. Ten minutes are plenty for us.
3. `finish`, and restart both again. Now the old secret is worthless.

The script never shows a secret. If you want to see that it worked, `uv run python scripts/ring.py` has to say 204 after every single restart.
