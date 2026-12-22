# Lab 35 stretch: a link that melts

The store can sign a web address. Whoever has the link may fetch this one file, until the time is up.

In `src/larkspur/stores/files.py`:

```python
    def link(self, card: FileCard, seconds: int) -> str:
        """An address that opens this one file, and stops working after a while."""
        return self.client.generate_presigned_url(
            "get_object", Params={"Bucket": self.bucket, "Key": card.key}, ExpiresIn=seconds
        )
```

A small script, `scripts/share_file.py`, first looks at the card (so the side is checked), and then prints the link:

```python
import sys

import anyio

from larkspur.settings import Settings
from larkspur.stores.files import FileStore


async def main(key: str) -> None:
    settings = Settings()
    store = FileStore(settings)
    print(store.link(await store.look(settings.side, key), seconds=60))


anyio.run(main, sys.argv[1])
```

```bash
link=$(uv run python scripts/share_file.py shared/merger-timetable.txt)
curl -s -o /dev/null -w "%{http_code}\n" "$link"
sleep 61
curl -s -o /dev/null -w "%{http_code}\n" "$link"
```

First 200, then 403.

**Why isn't this a tool for the AI?** A link works for anybody who has it, without a name. Our log would show that it was
made, and nothing about who opened it. Between two companies that aren't one yet, that isn't enough. For a holiday
photo it's perfect.
