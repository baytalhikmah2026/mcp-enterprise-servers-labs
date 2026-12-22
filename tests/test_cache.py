"""The shelf, made of a dictionary."""
import pytest
from redis.exceptions import ConnectionError

from larkspur.cache import MINUTE, Cache


class PaperShelf(dict):
    async def get(self, label):
        return super().get(label)

    async def set(self, label, value, ex):
        self[label] = value
        self.seconds = ex


class BrokenShelf:
    async def get(self, *values, **options):
        raise ConnectionError("asleep")

    set = get


class Cellar:
    """Counts how often somebody walks down."""

    def __init__(self, answer):
        self.answer, self.walks = answer, 0

    async def fetch(self):
        self.walks += 1
        return self.answer


async def ask(cache, side, cellar, value="cash"):
    return await cache.cached(side, "figures", "quillon", value, seconds=10 * MINUTE, fetch=cellar.fetch)


@pytest.mark.anyio
async def test_the_second_question_finds_it_on_the_shelf(settings):
    cache, cellar = Cache(settings, "finance", PaperShelf()), Cellar([{"amount": 412.0}])
    assert await ask(cache, "advisor", cellar) == await ask(cache, "advisor", cellar) == [{"amount": 412.0}]
    assert cellar.walks == 1
    assert 600 <= cache.shelf.seconds <= 660
    await ask(cache, "advisor", cellar, "revenue")  # another question, another jar
    assert cellar.walks == 2


@pytest.mark.anyio
async def test_each_side_has_its_own_jars(settings):
    cache = Cache(settings, "finance", PaperShelf())
    await ask(cache, "advisor", Cellar(["298 pumps"]))
    assert await ask(cache, "quillon", Cellar([])) == []


@pytest.mark.anyio
async def test_nothing_and_errors_are_not_kept(settings):
    cache, empty = Cache(settings, "finance", PaperShelf()), Cellar(None)
    await ask(cache, "advisor", empty)
    await ask(cache, "advisor", empty)
    assert empty.walks == 2 and not cache.shelf


@pytest.mark.anyio
async def test_without_a_shelf_it_is_only_slower(settings):
    cache, cellar = Cache(settings, "finance", BrokenShelf()), Cellar(["fine"])
    for _ in range(5):
        assert await ask(cache, "advisor", cellar) == ["fine"]
    assert cellar.walks == 5 and not cache.breaker.closed()
