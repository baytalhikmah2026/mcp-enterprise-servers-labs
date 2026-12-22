# Lab 51 stretch: who needs all that space?

`big.py`, anywhere outside of the project, for example `/tmp/big.py`:

```python
from importlib.metadata import distributions

sizes = {}
for package in distributions():
    files = (package.locate_file(file) for file in package.files or [])
    sizes[package.name] = sum(file.stat().st_size for file in files if file.is_file()) / 1e6
for name, size in sorted(sizes.items(), key=lambda pair: -pair[1])[:5]:
    print(f"{size:6.0f} MB  {name}")
```

The image doesn't contain this file, so Python reads it from standard input (that's the `-` at the end):

```bash
docker run --rm -i --entrypoint python larkspur:0.6.0 - </tmp/big.py
```

NumPy, pandas and blis lead the list. pandas comes with the client for Milvus, blis with spaCy, which finds the names that we
cover. So we do need them, but now we know what they cost.
