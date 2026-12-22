# Lab 47 stretch: a use without a review is a gap

Every use in `compliance/ai-uses.toml` gets the day when somebody last looked at it:

```toml
reviewed = 2026-12-23
```

In `src/larkspur/compliance.py`, the class `Use` learns the new field, and says when it's too old:

```python
    reviewed: date

    @property
    def stale(self) -> bool:
        return (date.today() - self.reviewed).days > 90
```

In `src/larkspur/templates/governance.html`, the cell with the person in charge shows it:

```html
<td>{{ use.in_charge }}<br><small class="{{ 'bad' if use.stale else '' }}">reviewed {{ use.reviewed }}</small></td></tr>
```

And in `tests/test_governance.py`:

```python
@pytest.mark.parametrize("days, stale", [(90, False), (91, True)])
def test_a_review_gets_old(settings, days, stale):
    from datetime import date, timedelta

    use = register(settings.compliance_dir).uses[0]
    assert use.model_copy(update={"reviewed": date.today() - timedelta(days=days)}).stale is stale
```

`reviewed` has no default on purpose. A use that somebody adds without a review stops the page with an error, and that's
better than a page that looks fine.
