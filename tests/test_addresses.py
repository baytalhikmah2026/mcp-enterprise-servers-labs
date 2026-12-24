"""The address book tells the truth: every door is in it, every entry has a door, and nobody sees a door they can't use."""
import json
from importlib import import_module
from pathlib import Path

import pytest
from mcp import Client, MCPError
from test_roles import SERVERS

from larkspur.addresses import fits, load, who_is_behind
from larkspur.security.labels import PLAIN, Labels
from larkspur.servers import inventory, plant_control

BOOK = load()
RULES = json.loads(Path("policies/data.json").read_text(encoding="utf-8"))


def sample(pattern: str) -> str:
    """An address as this pattern would make it."""
    for name, value in (("{document}", "a/b/c"), ("{key}", "a/b"), ("{+key}", "a/b"), ("{?version}", "")):
        pattern = pattern.replace(name, value)
    return pattern.replace("{", "").replace("}", "")


async def doors(settings) -> set[str]:
    """Every address in the code: what the servers offer, and what the tools open."""
    found = set(RULES["touches"].values())
    found.add("library://{document}")  # nobody opens this one directly, but the library checks every hit by this address
    for name in SERVERS:
        server = import_module(f"larkspur.servers.{name}").build_server(settings)
        found |= {template.uri_template for template in await server.list_resource_templates()}
        found |= {str(thing.uri) for thing in await server.list_resources()}
    return {sample(pattern) for pattern in found}


@pytest.mark.anyio
async def test_the_book_and_the_code_agree(settings):
    code = await doors(settings)
    assert [door for door in sorted(code) if not any(fits(entry.pattern, door) for entry in BOOK)] == []
    assert [entry.pattern for entry in BOOK if not any(fits(entry.pattern, door) for door in code)] == []


@pytest.mark.parametrize("entry", BOOK, ids=lambda entry: entry.pattern)
def test_every_entry_leads_somewhere(entry, settings):
    servers = json.loads(Path("infra/mcp/mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    assert PLAIN.fullmatch(entry.example) and fits(entry.pattern, entry.example)
    assert Labels(settings.policies_dir).place_of(entry.example), "no label, so nobody would ever get in"
    assert f"larkspur-{entry.server}" in servers or f"larkspur-{entry.server}-http" in servers


def test_every_scheme_with_a_rule_is_in_the_book():
    assert {place.split("://")[0] for place in RULES["labels"]} == {entry.scheme for entry in BOOK}


def test_a_second_spelling_leads_nowhere(settings):
    labels = Labels(settings.policies_dir)
    assert "opened by plant-control" in who_is_behind("plc://halls/hall-2", BOOK, labels)
    for address in ("PLC://halls/hall-2", "plc://halls/hall%2D2", "plc://halls/../halls/hall-2", "hall://hall-2"):
        assert "nobody gets in" in who_is_behind(address, BOOK, labels)


class PaperStock:
    async def levels(self):
        return [{"item": "tubing-set", "about": "Tubing", "free": 5, "reserved": 0, "a_day": 1, "days_left": 5,
                 "lead_days": 7, "order_now": True, "as_of": "2026-09-01T00:00:00Z"}]


@pytest.mark.anyio
async def test_patterns_are_only_shown_to_those_who_may_go_there(settings):
    async def patterns(server) -> list[str]:
        async with Client(server) as client:
            return [template.uri_template for template in (await client.list_resource_templates()).resource_templates]

    ours = settings.model_copy(update={"side": "halvenwick", "roles": "halvenwick-staff"})
    theirs = settings.model_copy(update={"side": "quillon", "roles": "quillon-staff"})
    assert await patterns(plant_control.build_server(ours)) == ["plc://halls/{hall}"]
    assert await patterns(plant_control.build_server(theirs)) == []

    async with Client(inventory.build_server(ours, store=PaperStock())) as client:
        assert '"free":5' in (await client.read_resource("stock://levels/tubing-set")).contents[0].text
        with pytest.raises(MCPError, match="no item called"):
            await client.read_resource("stock://levels/unicorn")
    async with Client(inventory.build_server(theirs, store=PaperStock())) as client:
        with pytest.raises(MCPError, match="other side"):
            await client.read_resource("stock://levels/tubing-set")
