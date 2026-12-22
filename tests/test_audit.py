"""The logbook: every access has two lines, and a changed line is noticed."""
import json

import pytest
from mcp import Client

from larkspur.client.agent import result_text
from larkspur.security.audit import Logbook, read_book
from larkspur.servers.dataroom import build_server

BRIEF = {"document": "shared/brief/deal-brief"}


def lines(settings) -> list[dict]:
    return list(read_book(settings.audit_dir / "dataroom-local.jsonl"))


@pytest.mark.anyio
async def test_one_line_before_and_one_after(client, settings):
    await client.call_tool("read_document", BRIEF)
    decision, answer = lines(settings)
    assert (decision["event"], decision["allow"], decision["opens"]) == ("decision", True, ["dataroom://shared/brief/deal-brief"])
    assert (answer["event"], answer["outcome"]) == ("answer", "ok")
    assert decision["request_id"] == answer["request_id"] and decision["user"] == "local"


@pytest.mark.anyio
async def test_a_no_is_written_down_too_but_never_a_value(settings):
    ines = settings.model_copy(update={"side": "quillon", "roles": "quillon-staff", "purpose": ""})
    async with Client(build_server(ines)) as client:
        await client.call_tool("read_document", {"document": "halvenwick/finance/q3-summary"})
        await client.call_tool("search_documents", {"query": "Hanna Beispiel"})
    refused, *_ = lines(settings)
    assert not refused["allow"] and refused["reasons"] == ["this belongs to the other side of the deal"]
    assert "Hanna" not in (settings.audit_dir / "dataroom-local.jsonl").read_text(encoding="utf-8")


@pytest.mark.anyio
async def test_what_cannot_be_written_does_not_happen(settings):
    settings.audit_dir.write_text("a file, where the folder should be")
    async with Client(build_server(settings)) as client:
        answer = await client.call_tool("read_document", BRIEF)
    assert answer.is_error and "logbook" in result_text(answer)


@pytest.mark.anyio
async def test_one_long_word_does_not_close_the_book(settings):
    async with Client(build_server(settings.model_copy(update={"purpose": "x" * 100_000}))) as client:
        assert (await client.call_tool("read_document", BRIEF)).is_error
    async with Client(build_server(settings)) as client:
        assert not (await client.call_tool("read_document", BRIEF)).is_error
    assert len(lines(settings)[0]["purpose"]) == 200
    with pytest.raises(ValueError, match="too long"):
        Logbook(settings.audit_dir, "dataroom-local").add({"user": "x" * 20_000})


def change(rows):
    rows[1] = rows[1].replace("ines", "owen")


def remove(rows):
    del rows[1]


def swap(rows):
    rows[1], rows[2] = rows[2], rows[1]


def insert(rows):
    rows.insert(1, json.dumps({"seq": 2, "user": "nobody"}))


def tear(rows):
    rows[1] = rows[1][:20]


@pytest.mark.parametrize("trick", [change, remove, swap, insert, tear])
def test_every_trick_is_noticed(tmp_path, trick):
    book = Logbook(tmp_path, "dataroom")
    for user in ("maren", "ines", "tobias", "maren"):
        book.add({"user": user})
    assert len(list(read_book(book.path))) == 4
    rows = book.path.read_text().splitlines()
    trick(rows)
    book.path.write_text("\n".join(rows) + "\n")
    with pytest.raises(ValueError, match="line 2"):
        list(read_book(book.path))
