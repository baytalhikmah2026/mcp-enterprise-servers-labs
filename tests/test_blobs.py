"""The file server, with a cupboard made of paper in place of the store."""
import pytest
from mcp import Client

from larkspur.servers.blobs import build_server
from larkspur.stores.files import FileStore, NoSuchFile
from larkspur.stores.vectors import visible

FILES = {
    "quillon/contracts/a.txt": b"abcdefghij",
    "halvenwick/inspections/b.pdf": b"%PDF-1.4 and so on",
    "shared/big.csv": b"x" * 200,
}


class PaperFiles:
    async def list(self, side):
        return [FileStore.card(key, len(data)) for key, data in FILES.items() if key.split("/")[0] in visible(side)]

    async def look(self, side, key):
        for card in await self.list(side):
            if card.key == key:
                return card
        raise NoSuchFile(key)

    async def read(self, card, start, length):
        return FILES[card.key][start : start + length]


@pytest.fixture
async def blobs(settings):
    settings.side, settings.max_part_bytes, settings.max_file_bytes = "advisor", 4, 100
    async with Client(build_server(settings, store=PaperFiles())) as client:
        yield client


@pytest.mark.anyio
async def test_a_text_comes_in_parts(blobs):
    answer = await blobs.call_tool("fetch_file", {"key": "quillon/contracts/a.txt", "part": 3})
    assert answer.content[0].text == "ij\n[part 3 of 3]"
    assert (await blobs.call_tool("fetch_file", {"key": "quillon/contracts/a.txt", "part": 4})).is_error


@pytest.mark.anyio
async def test_a_pdf_comes_as_a_pointer(blobs):
    answer = await blobs.call_tool("fetch_file", {"key": "halvenwick/inspections/b.pdf"})
    assert answer.content[1].type == "resource_link"
    assert answer.content[1].uri == "s3://deal-files/halvenwick/inspections/b.pdf"
    file = await blobs.read_resource(answer.content[1].uri)
    assert file.contents[0].blob  # the bytes, for a program


@pytest.mark.anyio
async def test_a_file_over_the_limit_stays_where_it_is(blobs):
    with pytest.raises(Exception, match="too large"):
        await blobs.read_resource("s3://deal-files/shared/big.csv")


@pytest.mark.anyio
async def test_the_other_side_s_file_looks_like_no_file(blobs, settings):
    settings.side = "quillon"
    theirs = await blobs.call_tool("fetch_file", {"key": "halvenwick/inspections/b.pdf"})
    nobodys = await blobs.call_tool("fetch_file", {"key": "halvenwick/inspections/z.pdf"})
    assert theirs.is_error and nobodys.is_error
    assert theirs.content[0].text.replace("b.pdf", "z.pdf") == nobodys.content[0].text
