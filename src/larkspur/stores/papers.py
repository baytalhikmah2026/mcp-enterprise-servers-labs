"""Public papers from arXiv: polite questions, small answers, and nothing in them that could surprise us."""
import re
import time
from pathlib import Path
from xml.etree import ElementTree

import anyio
import httpx2
from pydantic import BaseModel

from larkspur.settings import Settings

ARXIV = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
LARGEST = 1_000_000  # bytes; ten papers need a small part of that
PAUSE = 3  # seconds between two questions, as arXiv asks of everybody
EXAMPLE = Path("research/arxiv-example.xml")


class Paper(BaseModel):
    title: str
    authors: list[str]
    published: str
    address: str


class NoPapers(Exception):
    """arXiv doesn't answer, or it answers with something that isn't a list of papers."""


def read_answer(answer: bytes) -> list[Paper]:
    if len(answer) > LARGEST or b"<!DOCTYPE" in answer or b"<!ENTITY" in answer:
        raise NoPapers("too big, or with parts that a list of papers doesn't need")
    try:
        entries = ElementTree.fromstring(answer).findall(f"{ATOM}entry")
    except ElementTree.ParseError:
        raise NoPapers("that isn't XML") from None
    return [
        Paper(
            title=re.sub(r"\s+", " ", entry.findtext(f"{ATOM}title", "")).strip(),
            authors=[name.text or "" for name in entry.findall(f"{ATOM}author/{ATOM}name")],
            published=entry.findtext(f"{ATOM}published", "")[:10],
            address=entry.findtext(f"{ATOM}id", "").replace("http://", "https://", 1),
        )
        for entry in entries
    ]


class PaperStore:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self.settings, self.transport = settings, transport
        self.one_at_a_time, self.last = anyio.Lock(), 0.0

    async def find(self, words: list[str]) -> list[Paper]:
        if not self.settings.research_live:
            return read_answer(EXAMPLE.read_bytes())
        async with self.one_at_a_time:
            await anyio.sleep(max(0.0, self.last + PAUSE - time.monotonic()))
            try:
                async with httpx2.AsyncClient(transport=self.transport, timeout=20) as web:
                    answer = await web.get(
                        ARXIV, params={"search_query": " AND ".join(f"all:{word}" for word in words), "max_results": 5}
                    )
                    answer.raise_for_status()
            except httpx2.HTTPError as error:
                raise NoPapers(type(error).__name__) from None
            finally:
                self.last = time.monotonic()
        return read_answer(answer.content)
