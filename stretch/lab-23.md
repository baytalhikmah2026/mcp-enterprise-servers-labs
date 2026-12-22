# Lab 23 stretch: new certificates without a restart

In `src/larkspur/security/tls.py`, add two imports at the top, `import logging` and `import time`, and this function at the end:

```python
def keep_fresh(context: ssl.SSLContext, settings: Settings, seconds: float = 60) -> None:
    """Load our certificate and the revocation list again, over and over, while the server runs."""
    while True:
        time.sleep(seconds)
        try:
            context.load_cert_chain(*certificate(settings, settings.server_cert))
            if settings.revocation_list:
                context.load_verify_locations(settings.certs_dir / settings.revocation_list)
        except (OSError, SystemExit) as error:  # keep what we have, and try again in a minute
            logging.getLogger(__name__).warning("could not load the new certificates: %s", error)
```

In `src/larkspur/servers/http.py`, import it (and `threading`), and start it in `main`, below `tls = server_context(settings)`:

```python
    threading.Thread(target=keep_fresh, args=(tls, settings), daemon=True).start()
```

A context can be changed while it's in use: new connections get the new certificate, and open ones carry on
with the old. `daemon=True` means the thread stops when the server does. Try it: issue a certificate for
`visitor`, revoke it, run `scripts/certs.sh crl`, and wait a minute. The door closes without a restart.
