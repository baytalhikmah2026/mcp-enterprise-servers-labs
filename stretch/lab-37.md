# Lab 37 stretch: only wake me for alarms

A new resource, next to `latest`: `plant://{plant}/alarms`. Whoever subscribes to it hears about alarms, and about
nothing else.

In `src/larkspur/stores/plant.py`, remember which plants had an alarm. In `__init__`:

```python
        self.alarmed: set[str] = set()
```

In `take`:

```python
        if event.kind == "alarm":
            self.alarmed.add(event.plant)
```

In `announce`, `tell` gets a second word, the name of the resource:

```python
            changed, self.changed = self.changed, set()
            alarmed, self.alarmed = self.alarmed, set()
            for plant in changed:
                await tell(plant, "latest")
            for plant in alarmed:
                await tell(plant, "alarms")
```

In `src/larkspur/servers/plant_stream.py`:

```python
    async def tell(plant: str, name: str) -> None:
        await news.publish(ResourceUpdated(uri=f"plant://{plant}/{name}"))
```

```python
    @mcp.resource("plant://{plant}/alarms", name="alarms", title="Alarms of a plant", mime_type="text/plain")
    async def alarms(plant: Plant) -> str:
        """The alarms of one plant. Subscribe to it to be woken only when it matters."""
        try:
            await check()
        except ToolError as error:
            raise ResourceError(str(error)) from None
        return "\n".join(f"{event.time:%d %b %H:%M}  {event.text}" for event in feed.alarms[plant]) or "no alarms"
```

Subscribe to `plant://north/alarms`, and play the week: the news starts with the pressure test on 4 August. During
the flood of temperatures it stays quiet.
