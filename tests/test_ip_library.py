"""Search by meaning, without a model and without a database: three short arrows stand in for both."""
import pytest
from mcp import Client

from larkspur.servers.ip_library import build_server
from larkspur.stores.vectors import MemoryStore, Passage, closeness

PASSAGES = [
    Passage(id="quillon/gel#1", document="quillon/gel", side="quillon", text="A gel", vector=[1.0, 0.0]),
    Passage(id="halvenwick/pump#1", document="halvenwick/pump", side="halvenwick", text="A pump", vector=[0.9, 0.1]),
    Passage(id="shared/rules#1", document="shared/rules", side="shared", text="The rules", vector=[0.0, 1.0]),
]


class PaperEmbedder:
    async def question(self, text: str) -> list[float]:
        return [1.0, 0.0]


@pytest.fixture
async def library():
    store = MemoryStore()
    await store.add(PASSAGES)
    return store


async def ask(settings, store, side: str) -> list[str]:
    settings.side = side
    async with Client(build_server(settings, store=store, embedder=PaperEmbedder())) as client:
        answer = await client.call_tool("search_by_meaning", {"question": "slow release"})
    return [hit["document"] for hit in answer.structured_content["result"]]


def test_closeness_looks_at_the_direction_only():
    assert closeness([1, 0], [5, 0]) == pytest.approx(1)
    assert closeness([1, 0], [0, 3]) == pytest.approx(0)


@pytest.mark.anyio
async def test_the_best_comes_first_and_far_away_ones_are_left_out(settings, library):
    assert await ask(settings, library, "advisor") == ["quillon/gel", "halvenwick/pump"]
    settings.purpose = ""
    assert await ask(settings, library, "advisor") == ["halvenwick/pump"]  # Quillon's research needs a purpose


@pytest.mark.anyio
async def test_the_other_side_s_research_can_t_be_found(settings, library):
    assert await ask(settings, library, "quillon") == ["quillon/gel"]


@pytest.mark.anyio
async def test_deleting_a_document_takes_all_its_passages(library):
    await library.delete("quillon/gel")
    assert "quillon/gel#1" not in library.passages
