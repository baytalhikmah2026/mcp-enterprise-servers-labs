"""Find the lines that mention what somebody is looking for, across the data room."""
from collections.abc import Callable, Iterable

from larkspur.schemas import Hit


def find_lines(query: str, documents: Iterable[str], read: Callable[[str], str]) -> list[Hit]:
    """Lines that match more than half of the words in `query`, the best matches first. Capitals don't matter.

    A document's own name counts too, so "halvenwick recall" finds recall lines in Halvenwick's documents.
    """
    words = set(query.casefold().split())
    found = []
    for name in sorted(documents):
        for number, line in enumerate(read(name).splitlines(), start=1):
            place = f"{name} {line}".casefold()
            matches = sum(word in place for word in words)
            if line.strip() and matches * 2 > len(words):
                found.append((matches, Hit(document=name, line=number, text=line.strip()[:200])))
    found.sort(key=lambda pair: pair[0], reverse=True)  # lines with equal matches keep their order
    return [hit for _, hit in found]
