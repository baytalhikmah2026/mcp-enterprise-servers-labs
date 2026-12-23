"""larkspur-route: which server is this question for? A small model compares meanings; the big one isn't asked.

A router decides which door we knock at. Who may come in is still decided at the door.

Run:  uv run larkspur-route "Who supplies the soft tube?"
"""
import argparse
import logging
import tomllib
from pathlib import Path

import anyio
from pydantic import BaseModel, Field

from larkspur.embeddings import Embedder
from larkspur.settings import Settings

CARDS = Path("infra/mcp/routes.toml")


class Card(BaseModel):
    """What one server knows, in a sentence, and questions that people would ask it."""

    about: str
    examples: list[str] = Field(min_length=3)


class Route(BaseModel):
    """Where to go with a question. Empty: nobody on the team knows about this. Two: it was too close to call."""

    servers: list[str]
    scores: dict[str, float] = Field(description="every server, best first; 1 would be the same sentence")


def load_cards(path: Path = CARDS) -> dict[str, Card]:
    return {name: Card(**card) for name, card in tomllib.loads(path.read_text(encoding="utf-8")).items()}


def alike(one: list[float], other: list[float]) -> float:
    """How close two sentences are. All vectors have the length 1, so multiplying and adding up is enough."""
    return sum(a * b for a, b in zip(one, other, strict=True))


class Router:
    def __init__(self, settings: Settings, embedder: Embedder | None = None, cards: dict[str, Card] | None = None) -> None:
        self.settings = settings
        self.embedder = embedder or Embedder(settings)
        self.cards = cards or load_cards()
        self.known: dict[str, list[list[float]]] = {}

    async def learn(self) -> None:
        """Turn all cards into vectors, once and in one go."""
        names = [name for name, card in self.cards.items() for _ in (card.about, *card.examples)]
        texts = [text for card in self.cards.values() for text in (card.about, *card.examples)]
        for name, vector in zip(names, await self.embedder.documents(texts), strict=True):
            self.known.setdefault(name, []).append(vector)

    async def score(self, question: str) -> dict[str, float]:
        """Every server's best sentence, compared with the question."""
        if not self.known:
            await self.learn()
        asked = await self.embedder.question(question)
        best = {name: max(alike(asked, vector) for vector in vectors) for name, vectors in self.known.items()}
        return dict(sorted(best.items(), key=lambda pair: -pair[1]))

    def decide(self, scores: dict[str, float]) -> Route:
        """One server, two that are too close to call, or none. We'd rather say "nobody" than send you to the wrong desk."""
        (first, top), (second, next_best), *_ = scores.items()
        if top < self.settings.route_min_score:
            servers = []
        elif top - next_best < self.settings.route_margin:
            servers = [first, second]
        else:
            servers = [first]
        return Route(servers=servers, scores=scores)

    async def choose(self, question: str) -> Route:
        return self.decide(await self.score(question))


async def show(question: str) -> None:
    route = await Router(Settings()).choose(question)
    for name, score in route.scores.items():
        print(f"  {score:.2f}  {name}{'   <-' if name in route.servers else ''}")
    print(" and ".join(route.servers) or "nobody on the team knows about this")


def main() -> None:
    parser = argparse.ArgumentParser(description="Which server is this question for?")
    parser.add_argument("question")
    logging.basicConfig(level=logging.ERROR)
    anyio.run(show, parser.parse_args().question)
