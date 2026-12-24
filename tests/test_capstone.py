"""The three doors of the final question: only for this computer, each one counts, and the price vendor has none."""
import json
from pathlib import Path

import pytest
import yaml

from larkspur.network import PORTS

HOUSE = yaml.safe_load(Path("infra/compose/compose.yaml").read_text(encoding="utf-8"))["services"]
DOORS = yaml.safe_load(Path("infra/compose/capstone.yaml").read_text(encoding="utf-8"))["services"]


def test_these_three_and_nobody_else():
    assert set(DOORS) == {"finance", "ip-library", "market-wire"}


@pytest.mark.parametrize("name", DOORS)
def test_a_door_is_only_for_this_computer_and_it_counts(name):
    port = PORTS[name]
    assert DOORS[name]["ports"] == [f"127.0.0.1:{port}:{port}"]
    assert DOORS[name]["environment"]["LARKSPUR_VALKEY_URL"]  # without it, nobody would count the calls
    address = json.loads(Path("infra/mcp/mcp.json").read_text(encoding="utf-8"))["mcpServers"][f"larkspur-{name}-http"]["url"]
    assert address == f"https://localhost:{port}/mcp"


def test_the_price_vendor_has_no_door_no_folder_and_none_of_our_secrets():
    vendor = HOUSE["market-feed"]
    assert "ports" not in vendor and vendor["networks"] == ["c5-internal"] and vendor["volumes"] == []
    assert vendor["env_file"].endswith("/market.env")
