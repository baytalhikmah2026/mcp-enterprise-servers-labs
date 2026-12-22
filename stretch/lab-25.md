# Lab 25 stretch: sign out

A new file, `scripts/sign_out.py`:

```python
"""Forget the saved sign-in, here and at Keycloak.

Run from the project folder:  uv run python scripts/sign_out.py
"""
import anyio

from larkspur.client.agent import load_server
from larkspur.client.login import browser_auth
from larkspur.security.tls import client_context
from larkspur.settings import Settings


async def main() -> None:
    settings = Settings(login=True)
    address = load_server("larkspur-dataroom-http")
    me = browser_auth(address, settings, client_context(settings)).for_server(address)
    print("signed out, here and at Keycloak" if await me.delete_tokens() else "nothing left here; Keycloak had nothing to forget")


anyio.run(main)
```

`delete_tokens` empties the saved file and also tells Keycloak that the sign-in is over, so a copy of the saved file would be of no use to
anyone. A token that's already out there keeps working until it expires. That's one more reason for five minutes.

The next `--login` opens the browser again. If Keycloak doesn't ask for the password, that's because the
*browser* is still signed in there. A private window shows you the full sign-in.
