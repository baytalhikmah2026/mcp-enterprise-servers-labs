# Lab 43 stretch: a rule that ends by itself

In `policies/data.json`, the label gets a date:

```json
    "dataroom://halvenwick/contracts/": {
      "side": "halvenwick", "sensitivity": "clean-team", "purposes": ["valuation", "recall-check"],
      "until": "2027-03-31"
    },
```

In `src/larkspur/security/labels.py`, `Label` learns the new word, with `from datetime import date` at the top:

```python
    until: date | None = None  # after this day, nobody opens it for the clean team
```

And in `src/larkspur/security/rules.py`, right before the question about the purpose:

```python
    if label.until and who.at.date() > label.until and label.sensitivity == "clean-team":
        return "the clean team's access to this has ended"
```

The rule doesn't look at a clock. It takes the time from the context, where the gate wrote it down. That's why a
test can ask "what happens in April?" without waiting for April:

```python
def test_the_clean_team_ends():
    label = Label(side="halvenwick", sensitivity="clean-team", purposes=("recall-check",), until="2027-03-31")
    who = person("advisor", "recall-check")
    in_march, in_april = datetime(2027, 3, 31, tzinfo=UTC), datetime(2027, 4, 1, tzinfo=UTC)
    assert why_not(who.model_copy(update={"at": in_march}), label) is None
    assert "has ended" in why_not(who.model_copy(update={"at": in_april}), label)
```

(In `tests/test_rules.py`, import `Label` next to `Labels`.)
