"""The rules decide, and nobody else. Each test changes one thing and looks at what happens to the answer."""
import copy
import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, "scripts")
from decide import decide, memo  # noqa: E402

RULES = tomllib.loads(Path("examples/merger/rules.toml").read_text(encoding="utf-8"))
FACTS = {
    "quillon: margin in the last quarter": "11.9", "halvenwick: margin in the last quarter": "11.9", "quillon: change in cash": "-74.2",
    "recall: pumps": "298", "recall: customers": "3", "the drug needs a portion every": "30", "the pump can give one every": "10",
    "licence for the pump": "possible", "may leave: Norrvik": "0", "may leave: Lindholt Springs": "60",
}


def notes(**changes: str | None) -> dict:
    """The facts as we know them, with a few changes. None takes a fact away."""
    facts = {name: value for name, value in (FACTS | changes).items() if value is not None}
    return {"run_id": "r", "facts": [{"name": name, "value": value, "unit": "", "sources": ["q"]} for name, value in facts.items()],
            "proofs": [{"question": "q", "tool": "finance__x", "state": "answered", "reason": "", "server_line": 1},
                       {"question": "same-customers", "tool": "blobs__x", "state": "denied", "reason": "this is sealed", "server_line": 2}]}


def test_yes_but():
    answer = decide(notes(), RULES)
    assert answer.verdict == "conditions" and len(answer.conditions) == 4
    assert "Lindholt Springs (60 days), Norrvik (at once)" in answer.conditions[0]
    assert "this is sealed" in answer.unknown[0]


@pytest.mark.parametrize(("changes", "verdict"), [
    ({"licence for the pump": None}, "conditions, no plan B"),
    ({"the pump can give one every": "45"}, "no"),  # too slow for the drug: no reason left
    ({"the drug needs a portion every": None}, "no"),  # nobody could tell us: that's no reason, either
    ({"recall: pumps": "6000"}, "licence"),
    ({"halvenwick: margin in the last quarter": "3.0"}, "licence"),
    ({"quillon: margin in the last quarter": None}, "licence"),
])
def test_one_changed_fact_changes_the_answer(changes, verdict):
    assert decide(notes(**changes), RULES).verdict == verdict


def test_a_hole_is_never_a_zero():
    assert decide(notes(**{"quillon: margin in the last quarter": None}), RULES).why == ["nobody could tell us the margin of quillon"]
    unsure = decide(notes(**{"recall: pumps": None, "quillon: change in cash": None}), RULES).conditions
    assert sum("We couldn't." in line for line in unsure) == 2


def test_a_stricter_rule_changes_it_too():
    strict = copy.deepcopy(RULES)
    strict["red_lines"]["max_open_questions"] = 0
    assert decide(notes(), strict).verdict == "licence"


def test_the_memo_has_the_answer_and_keeps_your_words():
    page = memo(decide(notes(), RULES), notes(), RULES)
    assert "**Yes, but on conditions; and if they aren't met by 30 June 2027" in page
    assert "In my own words" in page and "finance, line 1" in page
    mine = page.replace("(your name)", "Mina Okafor").replace("(your three sentences for Maren)", "Yes, but.\n\nAsk again in June.")
    assert memo(decide(notes(), RULES), notes(), RULES, before=mine) == mine
