"""The router, with a stand-in for the embedding model: two sentences are alike if they share words."""
import json
import tomllib
from math import sqrt
from pathlib import Path

import pytest

from larkspur.client.connection import MCP_CONFIG
from larkspur.client.router import CARDS, Card, Router, load_cards

WORDS = "who supplies tube pump alarm now cash".split()
CHAIN = Card(about="supplies", examples=["who supplies the tube", "who supplies the pump", "supplies"])
PLANT = Card(about="alarm", examples=["alarm now", "pump alarm", "now"])


class CountsWords:
    async def documents(self, texts):
        return [self.vector(text) for text in texts]

    async def question(self, text):
        return self.vector(text)

    def vector(self, text):
        found = [float(word in text.lower().split()) for word in WORDS]
        length = sqrt(sum(found)) or 1
        return [number / length for number in found]


@pytest.mark.anyio
@pytest.mark.parametrize(("question", "servers"), [
    ("Who supplies the tube", ["graph"]),
    ("Is there an alarm now", ["plant-stream"]),
    ("pump", ["graph", "plant-stream"]),  # both could mean it
    ("What's the weather like", []),
])
async def test_one_desk_two_desks_or_nobody(settings, question, servers):
    router = Router(settings, CountsWords(), {"graph": CHAIN, "plant-stream": PLANT})
    settings.route_min_score, settings.route_margin = 0.5, 0.2
    assert sorted((await router.choose(question)).servers) == servers


def test_every_card_belongs_to_a_server_that_exists():
    names = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))["mcpServers"]
    assert {f"larkspur-{name}" for name in load_cards()} <= set(names)


def test_the_labelled_questions_fit_the_cards_and_are_new_to_them():
    questions = json.loads(Path("tests/data/routes.json").read_text(encoding="utf-8"))
    assert {one["server"] for one in questions} - {""} == set(load_cards())
    examples = {text for card in tomllib.loads(CARDS.read_text(encoding="utf-8")).values() for text in card["examples"]}
    assert not examples & {one["question"] for one in questions}  # otherwise we would only test its memory
