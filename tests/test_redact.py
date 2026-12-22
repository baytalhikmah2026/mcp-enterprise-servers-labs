"""Personal data: covered on the way out, everywhere, and nothing else is touched."""
from pathlib import Path

import pytest
from mcp import Client
from test_finance import PaperStore

from larkspur.client.agent import result_text
from larkspur.security.redact import by_pattern, in_data, in_text
from larkspur.servers.dataroom import build_server
from larkspur.servers.finance import build_server as finance_server

LETTER = "halvenwick/letters/p-3f9a"
PEOPLE = ["Femke", "Oosterdijk", "Joaquim", "Serrat", "femke.", "555 01", "8601"]


def as_caller(settings, roles: str, purpose: str):
    return settings.model_copy(update={"roles": roles, "purpose": purpose})


@pytest.mark.anyio
@pytest.mark.parametrize("roles, purpose, seen", [
    ("clean-team", "valuation", "From: <PERSON>, Norrvik Care Homes\nPhone: <PHONE>\nE-mail: <EMAIL>"),
    ("clean-team", "recall-check", "From: F. O., Norrvik Care Homes\nPhone: +47***23\nE-mail: f***@example.com"),
    ("advisor-lead", "recall-check", "From: Femke Oosterdijk, Norrvik Care Homes\nPhone: +47 555 01 423"),
], ids=["hide", "mask", "show"])
async def test_a_letter_for_three_callers(settings, roles, purpose, seen):
    async with Client(build_server(as_caller(settings, roles, purpose))) as client:
        answer = await client.call_tool("read_document", {"document": LETTER})
        same = await client.read_resource(f"dataroom://{LETTER}")
    for text in (result_text(answer), str(answer.structured_content["result"]), same.contents[0].text):
        assert seen in text and "infusion pumps ran too slowly" in text and "HV-0417" in text and "140" in text
        assert purpose == "recall-check" and roles == "advisor-lead" or not any(word in text for word in PEOPLE)


@pytest.mark.anyio
async def test_a_name_finds_no_letter(settings):
    async with Client(build_server(as_caller(settings, "clean-team", "valuation"))) as client:
        assert "letters" not in result_text(await client.call_tool("search_documents", {"query": "Oosterdijk"}))


@pytest.mark.anyio
async def test_a_row_about_a_person(settings):
    async with Client(finance_server(as_caller(settings, "clean-team", ""), store=PaperStore())) as client:
        answer = await client.call_tool("customer_contacts", {"customer": "Norrvik"})
    row = answer.structured_content["result"][0]
    assert (row["person_id"], row["customer"], row["name"]) == ("P-3f9a", "Norrvik Care Homes", "<PERSON>")
    assert not any(word in result_text(answer) for word in PEOPLE)


def test_the_facts_of_the_deal_stay():
    for path in Path("dataroom").rglob("*.md"):
        if "letters" not in path.parts:
            assert by_pattern(path.read_text(encoding="utf-8"), "hide") == path.read_text(encoding="utf-8"), path


def test_every_letter_keeps_its_number():
    for path in Path("dataroom/halvenwick/letters").glob("*.md"):
        covered = in_text(path.read_text(encoding="utf-8"), "hide", personal=True)
        assert f"HV-0417 (letter P-{path.stem[2:]})" in covered and "@" not in covered


def test_numbers_and_names_of_things_are_not_people():
    row = {"batch": "HV-0417", "name": "pressure valve", "pumps": 298, "delivered_on": "2026-07-14"}
    assert in_data(row, "hide", personal=False) == row
