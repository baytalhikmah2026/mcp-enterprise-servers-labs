"""A library that is searched by meaning. Three ways to keep it, and one set of questions for all of them."""
import math
from collections.abc import Sequence
from typing import Protocol

from pydantic import BaseModel, Field


class Passage(BaseModel):
    """One paragraph of a document, and the point in space that stands for its meaning."""

    id: str = Field(description="document#number")
    document: str
    side: str
    text: str
    vector: list[float] = Field(repr=False)


class Hit(BaseModel):
    """A paragraph that was found, and how close it is to the question: 1 is the same meaning."""

    document: str
    text: str
    score: float


def visible(side: str) -> list[str]:
    """Which rows a caller may find: their own side's and the shared ones; for advisors, everything."""
    return ["quillon", "halvenwick", "shared"] if side == "advisor" else [side, "shared"]


class VectorStore(Protocol):
    """What a library must be able to do. The side is part of the question, so no store can leave it out."""

    async def add(self, passages: Sequence[Passage]) -> None: ...

    async def search(self, side: str, vector: list[float], limit: int) -> list[Hit]: ...

    async def delete(self, document: str) -> None: ...

    async def close(self) -> None: ...


def closeness(a: Sequence[float], b: Sequence[float]) -> float:
    """The cosine of the angle between two arrows: 1 if they point the same way, 0 if they have nothing in common."""
    return math.sumprod(a, b) / (math.hypot(*a) * math.hypot(*b))


class MemoryStore:
    """Keeps everything in memory and compares with every passage. Fine for tests, and for a small library."""

    def __init__(self) -> None:
        self.passages: dict[str, Passage] = {}

    async def add(self, passages: Sequence[Passage]) -> None:
        self.passages |= {passage.id: passage for passage in passages}

    async def search(self, side: str, vector: list[float], limit: int) -> list[Hit]:
        hits = [
            Hit(document=p.document, text=p.text, score=round(closeness(vector, p.vector), 3))
            for p in self.passages.values()
            if p.side in visible(side)
        ]
        return sorted(hits, key=lambda hit: hit.score, reverse=True)[:limit]

    async def delete(self, document: str) -> None:
        self.passages = {key: p for key, p in self.passages.items() if p.document != document}

    async def close(self) -> None:
        pass
