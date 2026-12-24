"""The sealed room: whatever somebody writes into its plan later, there's still no way out."""
import yaml

ROOM = yaml.safe_load(open("infra/room/compose.yaml", encoding="utf-8"))


def test_no_way_out_and_no_way_in():
    assert all(network["internal"] for network in ROOM["networks"].values())
    for name, service in ROOM["services"].items():
        assert service["networks"] == ["room"], name
        assert "ports" not in service and "network_mode" not in service, name


def test_nothing_is_fetched_or_built_inside():
    for name, service in ROOM["services"].items():
        assert service["pull_policy"] == "never" and "build" not in service, name
        assert not service["image"].endswith("latest"), name
        for volume in service.get("volumes", []):
            assert volume.startswith("./"), f"{name}: {volume} isn't in the suitcase"
