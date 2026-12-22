"""Where a caller is: the smallest range wins, unknown is a no, and letters stay in Europe."""
import json

import pytest
from starlette.testclient import TestClient
from test_auth import token, verifier  # noqa: F401  (a fixture from there)
from test_gate import OUR_COMPUTER
from test_http import call_tool

from larkspur.security.regions import AddressBook
from larkspur.servers.http import create_app


@pytest.mark.parametrize("address, country, region", [
    ("192.0.2.44", "DE", "eu"),
    ("198.51.100.7", "US", "us"),
    ("198.51.100.99", "DE", "eu"),  # one office with a German line, in the middle of an American range
    ("2001:db8:e0::1", "FR", "eu"),
    ("8.8.8.8", "", "unknown"),
    ("not an address", "", "unknown"),
])
def test_the_smallest_range_wins(tmp_path, address, country, region):
    book = tmp_path / "addresses.csv"
    lines = ["range,country,region", "198.51.100.0/24,US,us", "192.0.2.0/24,DE,eu", "2001:db8:e0::/48,FR,eu"]
    book.write_text("\n".join([*lines, "198.51.100.99/32,DE,eu"]))
    assert AddressBook(book).look_up(address) == (country, region)


@pytest.fixture
def front(settings, verifier):  # noqa: F811
    settings = settings.model_copy(update={"behind_waf": True})
    with TestClient(create_app(settings, verifier), "https://localhost:8101") as web:
        yield web


def read(web, settings, address: str, document: str) -> str:
    """Read a document as a member of the clean team, calling from this address."""
    ticket = token(settings, side="advisor", roles=["clean-team"])
    headers = OUR_COMPUTER | {"X-Real-IP": address}
    answer = call_tool(web, "read_document", {"document": document}, token=ticket, **headers)
    return answer.json()["result"]["content"][0]["text"]


LETTER, BRIEF = "halvenwick/letters/p-3f9a", "shared/brief/deal-brief"


def test_a_letter_stays_in_europe(front, settings):
    assert "infusion pumps ran too slowly" in read(front, settings, "192.0.2.44", LETTER)
    assert "has to stay in the region eu, and you are calling from us" in read(front, settings, "198.51.100.7", LETTER)
    assert "Project Larkspur" in read(front, settings, "198.51.100.7", BRIEF)  # everything else travels


def test_from_nowhere_means_no(front, settings):
    assert "we can't tell where you are calling from" in read(front, settings, "8.8.8.8", BRIEF)


def test_the_logbook_knows_the_country_and_not_the_address(front, settings):
    read(front, settings, "198.51.100.7", LETTER)
    text = (settings.audit_dir / "dataroom.jsonl").read_text()
    line = json.loads(text.splitlines()[0])
    assert (line["country"], line["region"], line["allow"]) == ("US", "us", False) and "198.51" not in text
