"""The address book of the deal: every kind of address, whose it is, and which server opens it.

  uv run python -m larkspur.addresses                      the whole book
  uv run python -m larkspur.addresses plc://halls/hall-2   who's behind this address?
"""
import re
import sys
import tomllib
from pathlib import Path

from pydantic import BaseModel

from larkspur.security.labels import Labels
from larkspur.settings import Settings

BOOK = Path("infra/mcp/addresses.toml")


class Entry(BaseModel):
    """One kind of address."""

    pattern: str
    server: str
    about: str
    example: str

    @property
    def scheme(self) -> str:
        return self.pattern.split("://")[0]


def load(file: Path = BOOK) -> list[Entry]:
    return [Entry(**entry) for entry in tomllib.loads(file.read_text(encoding="utf-8"))["address"]]


def shape(pattern: str) -> str:
    """What stays when the names in the brackets don't matter: "s3://{bucket}/{+key}" becomes "s3://*/*"."""
    return re.sub(r"\{[^}]*\}", "*", re.sub(r"\{\?[^}]*\}", "", pattern))


def fits(pattern: str, address: str) -> bool:
    """Could this address have been made from this pattern? {name} is one piece, {+name} may have slashes in it."""
    pieces = re.split(r"(\{[^}]*\})", re.sub(r"\{\?[^}]*\}", "", pattern))
    kinds = ["[^/?]+" if piece.startswith("{") and piece[1] != "+" else "[^?]+" if piece.startswith("{") else re.escape(piece)
             for piece in pieces]
    return re.fullmatch("".join(kinds), address.split("?")[0]) is not None


def who_is_behind(address: str, book: list[Entry], labels: Labels) -> str:
    place = labels.place_of(address)
    if place is None:
        return f"{address}: not on the map, so nobody gets in"
    found = [entry for entry in book if fits(entry.pattern, address)]
    if not found:
        return f"{address}: lies in {place}, but nobody has written down who opens it"
    return "\n".join(f"{address}: {entry.about}; opened by {entry.server}; the rules for {place} apply" for entry in found)


def main() -> None:
    book = load()
    if len(sys.argv) > 1:
        print(who_is_behind(sys.argv[1], book, Labels(Settings().policies_dir)))
        return
    for entry in sorted(book, key=lambda entry: entry.pattern):
        print(f"{entry.pattern:45} {entry.server:14} {entry.about}")


if __name__ == "__main__":
    main()
