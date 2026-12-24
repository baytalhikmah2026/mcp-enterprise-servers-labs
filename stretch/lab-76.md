# Lab 76, Stretch Challenge: each server gets its own number of places

**`src/larkspur/settings.py`**, below `lake_wait_seconds`:

```python
    lake_places_for: dict[str, int] = {}  # for example {"ip-library": 5, "blobs": 20}; everybody else gets lake_places
```

**`src/larkspur/pool.py`**: in `__init__`, the first two lines become three:

```python
        self.settings, self.name = settings, name
        self.how_many = settings.lake_places_for.get(name, settings.lake_places)
        self.places = anyio.CapacityLimiter(self.how_many)
```

In `connect`, both limits use it (`max_connections=self.how_many`, `max_keepalive_connections=self.how_many`), and so does the warning in `place`:

```python
            log.warning("all %s places to %s are taken", self.how_many, self.name)
```

**`tests/test_pool.py`**, at the end:

```python
async def test_each_server_has_its_own_number_of_places(settings):
    settings.lake_places_for = {"ip-library": 5}
    places = {name: OpenLines(settings, name).places.total_tokens for name in ("ip-library", "blobs")}
    assert places == {"ip-library": 5, "blobs": 10}
```

In `infra/compose/compose.yaml`, the gateway gets the setting below its `environment`:

```yaml
    environment:
      <<: *front
      LARKSPUR_LAKE_PLACES_FOR: '{"ip-library": 5, "blobs": 20}'
```

How do you find good numbers? Not by thinking hard. Watch `larkspur_pool_waiting` for a few days. If somebody is always waiting and the server behind is bored, allow more. If the server behind is sweating, allow fewer.
