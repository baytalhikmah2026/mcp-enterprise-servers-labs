# Lab 15 Stretch Challenge: solution

Goal: `scripts/watch.py --all` listens to every resource the server lists.

In `main()` in `scripts/watch.py`, connect first, then decide what to listen to:

```python
    async with Client(SERVER) as client:
        if document == "--all":
            watched = [resource.uri for resource in (await client.list_resources()).resources]
        else:
            watched = [f"dataroom://{document}", HEALTH]
        async with client.listen(resources_list_changed=True, resource_subscriptions=watched) as events:
            print(f"listening for {len(watched)} addresses and new documents", flush=True)
```

The loop below stays as it is.

Try it, and change a document in a second terminal:

```bash
uv run python scripts/watch.py --all 2>/dev/null
```

```bash
echo "- Checked." >> dataroom/quillon/research/pipeline.md
```

```text
listening for 6 addresses and new documents
changed   dataroom://quillon/research/pipeline
          now ends with: - Checked.
```

Bring the document back with `git checkout -- dataroom`.

A document that arrives later is announced by `new list`, but its changes aren't: it wasn't on the list when you started. Start again to include it.
