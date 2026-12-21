"""Keep every file access inside the data room.

A path from outside (a client, a model, a file name in a document) is never trusted:
we resolve it to a real, absolute path first, and only then check where it points.
"""
from pathlib import Path


class OutsideDataRoom(ValueError):
    """The path points outside the data room."""


def safe_path(root: Path, relative: str | Path) -> Path:
    """Return the real path of `relative` inside `root`, or raise OutsideDataRoom."""
    root = root.resolve()
    candidate = (root / relative).resolve()  # removes "..", follows links
    if not candidate.is_relative_to(root):
        raise OutsideDataRoom(f"{str(relative)!r} is outside the data room")
    return candidate
