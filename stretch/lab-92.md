# Lab 92, Stretch Challenge: how far behind may the copy be?

At the moment, 60 minutes count for every question. But a quarter's revenue doesn't change in an hour, and a recalled batch can. So each question gets a limit of its own.

In `src/larkspur/stores/finance.py`, `COPIED` becomes a table instead of a set:

```python
# These questions the copy can answer, too, as long as it isn't older than this many minutes.
COPIED = {FIGURES: 24 * 60, BATCH: 10, DELIVERIES: 10, BATCHES: 10, DELIVERIES_OF_MANY: 10, CUSTOMER: 60}
```

`question in COPIED` still works, because `in` looks at the keys of a table. Only the comparison in `from_copy` changes:

```python
if as_of is None or (datetime.now(UTC) - as_of).total_seconds() > COPIED[question] * 60:
```

The setting `copy_oldest_minutes` isn't needed any more, so take it out of `settings.py` and out of `FinanceStore.__init__`.

And a test in `tests/test_copy.py`: the same copy, half an hour old, and two questions.

```python
@pytest.mark.anyio
async def test_each_question_has_its_own_limit(settings):
    finance = store(settings, Paper(error=DOWN), Paper([ROW], age=1800))
    assert await finance.rows("advisor", FIGURES)  # half an hour doesn't matter to a quarter
    with pytest.raises(NotInTheCopy):
        await finance.rows("advisor", BATCH, "HV-0417")  # for a batch, it can matter a lot
```

(Import `BATCH` at the top, too.)

**Why these numbers?** They aren't technical. Ask the people who work with the answer: "What could go wrong if this is ten minutes old? And a day?" Then write down what they say. In the next lab, this question gets a name.
