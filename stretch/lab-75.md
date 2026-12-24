# Lab 75, Stretch Challenge: four bytes are enough

**`scripts/formats.py`**: `from array import array` joins the imports at the top. Below `FORMATS`:

```python
def pack_small(numbers: list[float]) -> bytes:
    """4 bytes per number ("f"), as one block."""
    return msgpack.packb(array("f", numbers).tobytes())


def open_small(jar: bytes) -> list[float]:
    return array("f", msgpack.unpackb(jar)).tolist()
```

And at the very end of the file:

```python
vector = THINGS["one vector"]
jar = pack_small(vector)
furthest = max(abs(before - after) for before, after in zip(vector, open_small(jar), strict=True))
print(f"  {'msgpack, 4 bytes each':24}{len(jar):>8,}{microseconds(lambda: pack_small(vector))}{microseconds(lambda: open_small(jar))}")
print(f"  the largest difference: {furthest:.10f}")
```

You should see 3,075 bytes: 768 numbers with 4 bytes each, and 3 bytes that say how long the block is. The largest difference is smaller than 0.0000001.

**What did you give up?** With 4 bytes, a number keeps about seven digits. That's why `==` doesn't work any more, and the script shows the largest difference instead. For our vectors, nothing is lost at all: the model gave us 4-byte numbers in the first place, and Python had only blown them up. For **money**, it's the wrong idea. `0.1` already isn't exact with 8 bytes, and with 4 the cents start to wander.

One more thing: the block says nothing about the order of its bytes. All common computers today start with the smallest one ("little-endian"), so it's fine on our shelf. In a file for somebody else, you'd write it down.
