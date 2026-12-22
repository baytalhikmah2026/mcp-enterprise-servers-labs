# Lab 46 stretch: patient numbers

Norrvik's patient numbers look like `MRN-204417`: three letters, a dash and six digits. In
`src/larkspur/security/redact.py`, `PATTERNS` gets one more line:

```python
    "PATIENT": re.compile(r"\bMRN-\d{6}\b"),
```

And in `tests/test_redact.py`:

```python
@pytest.mark.parametrize("text, covered", [
    ("The pump was with patient MRN-204417.", "The pump was with patient <PATIENT>."),
    ("Batch HV-0417, 204417 readings", "Batch HV-0417, 204417 readings"),
])
def test_patient_numbers(text, covered):
    assert by_pattern(text, "hide") == covered
```

A pattern is the right tool, because these numbers have a form. No model is needed, and the rule works in every
answer of every server. The second test matters as much as the first one: a cover that also hides ordinary numbers
would make the answers useless.
