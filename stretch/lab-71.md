# Lab 71, Stretch Challenge: a stricter door

In `src/larkspur/security/attestation.py`, `check` gets one more argument:

```python
def check(token: str, public_key: str, program: str, newest: int = 0) -> Pass:
```

and, just above the last line, one more question:

```python
    if newest and time.time() - claims["iat"] > newest:
        raise NotProven("this pass is genuine, but too old for this door")
```

The test, at the end of `tests/test_attestation.py`:

```python
def test_a_stricter_door():
    claims = jwt.decode(issue(PRIVATE, NAME, "a", NONCE, {NAME: "a"}), options={"verify_signature": False})
    two_minutes_ago = claims | {"iat": claims["iat"] - 120, "exp": claims["exp"] - 120}
    token = jwt.encode(two_minutes_ago, PRIVATE, algorithm="ES256")
    assert check(token, PUBLIC, NAME).program == NAME
    with pytest.raises(NotProven, match="too old for this door"):
        check(token, PUBLIC, NAME, newest=60)
```

Why `iat` and not `exp`? The office decides how long a pass is good for, and that may change one day. When it was *made* is a fact. The guard can draw its own conclusion from it.
