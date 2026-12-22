# Lab 28 stretch: sealed with a signature

In `src/larkspur/security/crypto.py`, `lock` takes the writer's name, puts it into the envelope where everybody
can read it, and seals it in through the label:

```python
    def lock(self, name: str, text: str, by: str = "") -> str:
```

```python
        ciphertext = AESGCM(data_key).encrypt(nonce, text.encode(), self.label(name, by))
```

```python
            "kid": self.current,
            "by": by,
```

`unlock` uses what the envelope says. If somebody changed it, the label is another one and the note won't open:

```python
            label = self.label(name, parts.get("by", ""))
            return AESGCM(self.data_key(parts)).decrypt(nonce, ciphertext, label).decode()
```

```python
    @staticmethod
    def label(name: str, by: str = "") -> bytes:
        """Not secret, but sealed in: a note that is given another name or writer no longer opens."""
        return f"larkspur-note:{VERSION}:{name}{':' + by if by else ''}".encode()
```

In `write_note`, pass the verified caller on:

```python
        path.write_text(note_lock.lock(name, text, by=caller_id()), encoding="utf-8")
```

Notes from before have no writer, so their label stays the same and they still open.

This proves that nobody changed the name *without the key*. It isn't a signature in the legal sense: whoever has
the master key could write any name. For that you'd need a key that only the writer holds.
