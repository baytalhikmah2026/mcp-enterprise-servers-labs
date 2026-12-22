# Lab 49 stretch: where do they call from?

In `src/larkspur/compliance.py`, `Facts` counts one more thing:

```python
    countries: Counter[str] = Counter()
```

In `count`, below the line that counts tools:

```python
    facts.countries[line.get("country") or line.get("region") or "before Lab 49"] += 1
```

In `src/larkspur/templates/governance.html`, above the section with the logbooks:

```html
<section>
<h2>Where the requests came from</h2>
<table>
{% for country, requests in facts.countries.most_common() %}
<tr><td>{{ country }}</td><td>{{ requests }}</td></tr>
{% endfor %}
</table>
</section>
```

And in `tests/test_regions.py`, with `from larkspur.compliance import look_at_the_books` at the top:

```python
def test_the_page_can_count_countries(front, settings):
    for address in ("198.51.100.7", "198.51.100.7", "192.0.2.44"):
        read(front, settings, address, BRIEF)
    assert look_at_the_books(settings).countries == {"US": 2, "DE": 1}
```

Old lines have no country. We don't guess one for them, and we don't change them: the chain would notice.
