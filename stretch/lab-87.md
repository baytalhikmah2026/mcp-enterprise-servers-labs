# Lab 87, Stretch Challenge: the newest letter goes first

In `src/larkspur/edge/keeper.py`, `deliver` becomes:

```python
async def deliver(diary: Diary, office: httpx2.AsyncClient) -> int:
    """Send what's waiting: the newest summary first, then the old ones in their order. Only a confirmed one counts as sent."""
    done, waiting = 0, diary.waiting()
    newest = diary.last(1) if waiting else []
    for summary in newest + [old for old in waiting if old not in newest]:
        await send(office, summary)
        diary.confirmed(summary.number)
        done += 1
    return done
```

One of our tests looked at the order, and it's right to complain. In `tests/test_edge.py`, the last line of `test_a_dead_line_loses_nothing` now says what's really important, that all of them are there:

```python
    assert sorted(arrived(line)) == [1, 2, 3] and not diary.waiting()
```

and the last line of `test_a_lost_answer_doubles_nothing`:

```python
    assert sorted(arrived(line)) == [1, 2, 3]
```

**Why doesn't the office mind the order?** Because every letter carries its number and its time. The office doesn't need to guess from the order of arrival when something happened.
**Why `diary.last(1)` and not `waiting[-1]`?** `waiting()` stops after 500. After a long night without a line, number 500 isn't the newest one.
