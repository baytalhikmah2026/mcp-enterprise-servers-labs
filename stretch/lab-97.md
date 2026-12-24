# Lab 97, Stretch Challenge: how much goes into research?

## 1. Two questions

In `examples/merger/questions.toml`:

```toml
[[question]]
id = "quillon-research"
tool = "finance__quarterly_figures"
arguments = { company = "quillon", item = "research spending" }

[[question]]
id = "halvenwick-research"
tool = "finance__quarterly_figures"
arguments = { company = "halvenwick", item = "research spending" }
```

## 2. One fact

In `about_money` in `src/larkspur/client/merger.py`, the loop gets one word more:

```python
    for item in ("revenue", "profit", "cash", "research"):
```

And before `return facts`:

```python
    if "revenue" in rows and "research" in rows:
        share = (sum(rows["research"]) / sum(rows["revenue"]) * 100).quantize(Decimal("0.1"))
        facts.append(Fact(name=f"{company}: research spending", value=str(share), unit="percent of the revenue",
                          how="four quarters added up, then divided", sources=[f"{company}-revenue", f"{company}-research"]))
```

## 3. The proof

In `tests/test_merger.py`:

```python
def test_research_needs_both_answers():
    found = {"quillon-revenue": answered("quillon-revenue", quarters(100, 100, 100, 100)),
             "quillon-research": answered("quillon-research", quarters(20, 20, 20, 40))}
    assert "25.0" in [fact.value for fact in work_out(found)]
    del found["quillon-research"]
    assert not [fact for fact in work_out(found) if "research" in fact.name]
```

The share is a good number for comparing the two, because it needs no exchange rate: euros divided by euros, and dollars divided by dollars.
