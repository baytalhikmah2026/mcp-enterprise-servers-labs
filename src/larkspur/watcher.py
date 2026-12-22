"""Notice new, changed and deleted documents by looking at their file times every few seconds."""
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path

import anyio

log = logging.getLogger(__name__)


def file_times(room: Path) -> dict[Path, int]:
    """When each document was last saved."""
    return {path: path.stat().st_mtime_ns for path in room.rglob("*.md")}


async def watch_documents(room: Path, seconds: float, on_change: Callable[[Path], Awaitable[None]]) -> None:
    """Call on_change(path) for every document that appears, is saved again or disappears."""
    before = file_times(room)
    while True:
        await anyio.sleep(seconds)
        try:
            now = file_times(room)
        except FileNotFoundError:  # a file disappeared while we looked: try again next time
            continue
        for path in sorted(before.keys() | now.keys()):
            if now.get(path) == before.get(path):
                continue
            try:
                await on_change(path)
            except Exception:  # one unreadable file must not stop the watch
                log.exception("could not take in %s", path.name)
        before = now
