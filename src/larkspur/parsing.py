"""From a PDF to text, in a process of its own. A file from outside may be broken, enormous, or made to hurt us."""
import hashlib
from io import BytesIO

import anyio
from anyio import to_process
from pydantic import BaseModel, Field
from pypdf import PdfReader
from pypdf.errors import PyPdfError

SECONDS = 20  # for one file. After that, the process is stopped, whatever it's doing
MOST_PAGES = 300
TINY = 4  # points. Nobody can read print this small, so why is it there?


class CannotRead(Exception):
    """This file can't be used as evidence. The text says why."""


class Page(BaseModel):
    number: int
    text: str
    visible: str = Field(description="the same without the hidden part: what a person would see")
    hidden: str = Field(description="print that is too small for any reader")


class Parsed(BaseModel):
    """What was in the file, and exactly which file that was."""

    sha256: str
    pages: list[Page]
    attachments: int


def read_pdf(data: bytes) -> dict:
    """Runs in the other process. Only simple things come back: text and numbers."""
    try:
        reader = PdfReader(BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise CannotRead("it's locked with a password")
        if len(reader.pages) > MOST_PAGES:
            raise CannotRead(f"it has more than {MOST_PAGES} pages")
        pages = []
        for number, page in enumerate(reader.pages, 1):
            seen: list[str] = []
            tiny: list[str] = []

            def look(text: str, around, place, font, size: float, seen=seen, tiny=tiny) -> None:
                small = text.strip() and abs(size * place[3] * around[3]) < TINY  # the size on paper, after all scaling
                (tiny if small else seen).append(text)

            text = page.extract_text(visitor_text=look)
            pages.append({"number": number, "text": text.strip(), "visible": "".join(seen), "hidden": " ".join("".join(tiny).split())})
        return {"pages": pages, "attachments": len(reader.attachments)}
    except PyPdfError as error:
        raise CannotRead(f"it's damaged ({type(error).__name__})") from None


async def parse(data: bytes) -> Parsed:
    """Read a PDF next door. If that takes too long, the door is closed and the room is cleared."""
    try:
        with anyio.fail_after(SECONDS):
            found = await to_process.run_sync(read_pdf, data, cancellable=True)
    except TimeoutError:
        raise CannotRead(f"reading it takes longer than {SECONDS} seconds") from None
    except anyio.BrokenWorkerProcess:
        raise CannotRead("the program that was reading it has fallen over") from None
    return Parsed(sha256=hashlib.sha256(data).hexdigest(), **found)
