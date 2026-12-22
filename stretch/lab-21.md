# Lab 21 Stretch: solution

Goal: `http://localhost:8101/healthz` answers `ok` while the server runs, so another program can check on it.

In `src/larkspur/servers/http.py`, below the `metrics` route inside `create_app`:

```python
    @mcp.custom_route("/healthz", methods=["GET"])
    async def healthz(request: Request) -> Response:
        """For programs that only want to know whether we are up. Says nothing about the data."""
        return Response("ok", media_type="text/plain")
```

Restart the server, then:

```bash
curl -i http://localhost:8101/healthz
```

The answer starts with `HTTP/1.1 200 OK` and ends with `ok`.

Why so little? This address asks nobody who they are. The number of documents, the version or the
folder names would help a curious stranger more than they help you.
