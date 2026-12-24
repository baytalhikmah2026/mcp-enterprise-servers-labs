# Lab 99, Stretch Challenge: a question that somebody has asked before

## 1. The shelf

In `src/larkspur/servers/ip_library.py`, two imports and one line in `build_server`, below `embedder = …`:

```python
from larkspur.cache import HOUR, Cache
```

```python
    cache = Cache(settings, "ip-library")
```

And in `search_by_meaning`, the vector comes from the shelf if it's there:

```python
            vector = await cache.cached(
                "everyone", "vector", settings.embed_model, question, seconds=HOUR, fetch=lambda: embedder.question(question)
            )
            hits = await library["store"].search(side, vector, 20)
```

## 2. Is that allowed?

The *vector* is the same for everybody, so "everyone" is right. The *search* still runs for each caller with their own side, and afterwards the judge's list decides again. We never put the passages on a shared shelf!

And the question itself? On the jar, there's only a hash of it (Lab 39). Nobody can read from the shelf what the researchers are interested in. The name of the model belongs in the label, too: with another model, the old vectors would be nonsense.

## 3. The test

In `tests/test_ip_library.py`. The library is the practice one from the top of the file, and the shelf is the dictionary from `tests/test_cache.py`:

```python
from larkspur.cache import Cache
from larkspur.servers import ip_library
from test_cache import PaperShelf


@pytest.mark.anyio
async def test_the_same_question_needs_the_model_only_once(settings, library, monkeypatch):
    asked, shelf = [], PaperShelf()

    class Counting:
        async def question(self, text: str) -> list[float]:
            asked.append(text)
            return [1.0, 0.0]

    monkeypatch.setattr(ip_library, "Cache", lambda settings, server: Cache(settings, server, shelf))
    settings.side = "quillon"
    async with Client(build_server(settings, store=library, embedder=Counting())) as client:
        first = await client.call_tool("search_by_meaning", {"question": "How often?"})
        second = await client.call_tool("search_by_meaning", {"question": "How often?"})
    assert asked == ["How often?"]
    assert first.structured_content == second.structured_content
```

## 4. An honest look at the result

In our crowd, *all* researchers ask the same question. So the shelf makes the test look fantastic, and real life much less so. If you want to know what it's worth, look at the counter `larkspur_cache_requests_total` after a normal week: how many questions were really asked twice?
