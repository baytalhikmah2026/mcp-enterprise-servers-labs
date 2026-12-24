"""What may leave the house in a search box? A search is a message to a stranger, too."""
import re
import tomllib
from enum import Enum
from pathlib import Path

WORDS = Path("research/words.toml")


class Way(Enum):
    GO = "only ordinary words"
    ASK = "a person decides"
    STOP = "never"


class Outgoing:
    def __init__(self, file: Path = WORDS) -> None:
        words = tomllib.loads(file.read_text(encoding="utf-8"))
        self.never, self.public = words["never"], set(words["public"])

    def check(self, search: str) -> Way:
        """The strict question first. For it, we push the letters together, so that "Q B-17" doesn't slip through."""
        together = re.sub(r"[^a-z0-9]", "", search.lower())
        if any(word in together for word in self.never):
            return Way.STOP
        unknown = [word for word in search.lower().split() if word not in self.public]
        return Way.ASK if unknown else Way.GO
