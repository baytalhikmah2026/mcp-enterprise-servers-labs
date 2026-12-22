"""Refusals that help: they say what went wrong and what to try next, and never how the server works inside."""
import re
from collections.abc import Iterable
from difflib import get_close_matches

from mcp.server.mcpserver.exceptions import ToolError


def unknown_document(document: str, documents: Iterable[str]) -> ToolError:
    """The refusal for a document that isn't there, with the closest real name if it looks like a typing slip.

    Names with other numbers are never suggested: q4 is not a misspelt q3, it is a different document.
    """
    numbers = re.findall(r"\d+", document)
    same_numbers = [name for name in sorted(documents) if re.findall(r"\d+", name) == numbers]
    closest = get_close_matches(document, same_numbers, n=1, cutoff=0.8)
    if closest:
        return ToolError(f"no document called {document!r}; did you mean {closest[0]!r}?")
    return ToolError(f"there is no document {document!r} in the data room. Tell the user it is missing.")
