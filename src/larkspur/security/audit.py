"""The logbook: one line before every access and one after it. Each line holds the hash of the line before."""
import fcntl
import hashlib
import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, BinaryIO

import anyio

START = "0" * 64  # what the very first line holds, because there is no line before it
LONGEST = 16_384  # bytes in one line. A longer one could hide the end of the book from last_line


def fingerprint(line: dict[str, Any]) -> str:
    """The hash of a line, over everything in it except the hash itself."""
    words = {name: value for name, value in line.items() if name != "hash"}
    plain = json.dumps(words, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(plain.encode()).hexdigest()


def last_line(book: BinaryIO) -> dict[str, Any]:
    end = book.seek(0, os.SEEK_END)
    book.seek(max(0, end - 65_536))  # enough for the last line, even when the book is thick
    lines = book.read().splitlines()
    return json.loads(lines[-1]) if lines else {"seq": 0, "hash": START}


class Logbook:
    def __init__(self, folder: Path, name: str) -> None:
        self.path = folder / f"{name}.jsonl"

    def add(self, line: dict[str, Any]) -> dict[str, Any]:
        """Write one line and wait until it is really on the disk."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a+b") as book:
            fcntl.flock(book, fcntl.LOCK_EX)  # one writer at a time; closing the file unlocks it
            before = last_line(book)
            line = {"seq": before["seq"] + 1, "ts": datetime.now(UTC).isoformat(timespec="milliseconds")} | line
            line["prev"] = before["hash"]
            line["hash"] = fingerprint(line)
            text = json.dumps(line, ensure_ascii=False).encode() + b"\n"
            if len(text) > LONGEST:
                raise ValueError("this line is too long for the book")
            book.write(text)
            book.flush()
            os.fsync(book.fileno())
        return line

    async def write(self, line: dict[str, Any]) -> None:
        with anyio.CancelScope(shield=True):  # even if the caller has hung up: what happened, happened
            await anyio.to_thread.run_sync(self.add, line)


def read_book(path: Path) -> Iterator[dict[str, Any]]:
    """Every line, in order. Stops with a ValueError at the first one that doesn't fit the line before it."""
    seq, before = 0, START
    with path.open(encoding="utf-8") as book:
        for text in book:
            seq += 1
            try:
                line = json.loads(text)
            except ValueError:
                raise ValueError(f"line {seq} can't be read") from None
            if line.get("seq") != seq or line.get("prev") != before:
                raise ValueError(f"line {seq} doesn't follow the line before it")
            if line.get("hash") != fingerprint(line):
                raise ValueError(f"line {seq} was changed")
            before = line["hash"]
            yield line
