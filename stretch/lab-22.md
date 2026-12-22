# Lab 22 stretch: only the newest TLS

In `src/larkspur/security/tls.py`, one more line in `server_context`, before `return context`:

```python
    context.minimum_version = ssl.TLSVersion.TLSv1_3
```

Restart the server and offer it only the older version:

```bash
C=infra/certs/out
curl -sS --tls-max 1.2 --cacert $C/ca.crt --cert $C/agent.crt --key $C/agent.key https://localhost:8101/metrics
```

```text
curl: (35) TLS connect error: error:0A000126:SSL routines::unexpected eof while reading
```

The data room hung up during the greeting. (Other versions of curl may word it as `alert protocol version`.)

Without `--tls-max 1.2`, the same command still works, and so does `scripts/check_secure.py`. TLS 1.2 isn't
broken, so this is a choice and not a repair: every caller in this project is ours and speaks 1.3, so we can
leave the older version out. A public website would think about its visitors first.
