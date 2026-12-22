# Lab 50 transfer task: a hospital's medicine cabinet

`examples/cabinet.py`:

```python
"""Five house rules for a medicine cabinet, checked against its logbook. The program counts; people judge."""
from collections.abc import Callable
from typing import Literal, NamedTuple

Status = Literal["evidence found", "broken", "needs a person"]


class Opening(NamedTuple):
    """One line from the cabinet's logbook."""

    day: str
    nurse: str
    second: str  # who watched, or "" if nobody did
    medicine: str
    strong: bool
    left: int  # how many packs were in the cabinet afterwards


class Finding(NamedTuple):
    rule: str
    status: Status
    facts: str


def named(book: list[Opening]) -> tuple[Status, str]:
    nameless = [line.day for line in book if not line.nurse]
    return ("broken", f"no name on {', '.join(nameless)}") if nameless else ("evidence found", f"{len(book)} openings")


def two_people(book: list[Opening]) -> tuple[Status, str]:
    alone = [f"{line.day} {line.nurse}" for line in book if line.strong and line.second in ("", line.nurse)]
    return ("broken", f"alone: {', '.join(alone)}") if alone else ("evidence found", "always two people")


def never_below_zero(book: list[Opening]) -> tuple[Status, str]:
    wrong = [line.day for line in book if line.left < 0]
    return ("broken", f"impossible count on {', '.join(wrong)}") if wrong else ("evidence found", "every count is possible")


def refilled(book: list[Opening]) -> tuple[Status, str]:
    empty = sorted({line.medicine for line in book if line.left == 0})
    return ("needs a person", f"empty: {', '.join(empty)}. Was it ordered?") if empty else ("evidence found", "nothing ran out")


def trained(book: list[Opening]) -> tuple[Status, str]:
    nurses = sorted({line.nurse for line in book if line.nurse})
    return "needs a person", f"The book can't know this. Please check: {', '.join(nurses)}"


RULES: dict[str, Callable[[list[Opening]], tuple[Status, str]]] = {
    "Every opening has a name": named,
    "Strong medicine needs two people": two_people,
    "The count is never below zero": never_below_zero,
    "Nothing runs out": refilled,
    "Only trained nurses open it": trained,
}


def report(book: list[Opening]) -> list[Finding]:
    if not book:
        raise ValueError("an empty logbook proves nothing")
    return [Finding(rule, *look(book)) for rule, look in RULES.items()]
```

`examples/test_cabinet.py`:

```python
import pytest
from cabinet import Opening, report

GOOD = Opening("Mon", "Ida", "Omar", "morphine", True, 4)


def statuses(*book: Opening) -> list[str]:
    return [finding.status for finding in report(list(book))]


def test_a_good_week_still_needs_a_person():
    assert statuses(GOOD) == ["evidence found"] * 4 + ["needs a person"]


def test_alone_with_strong_medicine():
    findings = report([GOOD, GOOD._replace(day="Tue", second="Ida")])
    assert findings[1].status == "broken" and "Tue Ida" in findings[1].facts


def test_an_empty_book_is_not_a_good_book():
    with pytest.raises(ValueError, match="proves nothing"):
        report([])
```

```bash
uv run pytest -q examples/test_cabinet.py
```

Did your watcher rule notice that Ida watched herself on Tuesday? A name in the field isn't yet a second person.
The rule about training stays with a person on purpose. The logbook has no idea who was trained, and a program that
answers anyway is worse than one that asks.
