"""The border: the second site gets the folders on the list, and nothing that has to stay in the EU."""
import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml

LIST = tomllib.loads(Path("infra/regions/border.toml").read_text(encoding="utf-8"))
LABELS = json.loads(Path("policies/data.json").read_text(encoding="utf-8"))["labels"]
AT_HOME = [place.replace("://", "/") for place, label in LABELS.items() if label.get("region") == "eu"]


def crossing(how: str) -> set[str]:
    return {entry["what"] for entry in LIST["crosses"] if entry["how"] == how}


def covers(folder: str, place: str) -> bool:
    """Is one of the two inside the other? Both directions are bad."""
    folder, place = folder.rstrip("/") + "/", place.rstrip("/") + "/"
    return folder.startswith(place) or place.startswith(folder)


def test_the_us_site_sees_the_folders_on_the_list():
    values = Path("infra/terraform/cluster/us.tfvars").read_text(encoding="utf-8")
    folders = re.search(r"folders = \[(.*?)\]", values, re.DOTALL)[1]
    assert set(re.findall(r'"([^"]+)"', folders)) == crossing("folder")


@pytest.mark.parametrize("folder", sorted(crossing("folder")))
def test_nothing_on_the_list_has_to_stay_at_home(folder):
    assert not [place for place in AT_HOME if covers(folder, place)]
    assert Path(folder).is_dir()


def test_the_us_site_knows_where_it_stands():
    overlay = yaml.safe_load(Path("infra/k8s/overlays/us/kustomization.yaml").read_text(encoding="utf-8"))
    patch = next(one["patch"] for one in overlay["patches"] if one["target"].get("name") == "dataroom-blue")
    settings = yaml.safe_load(patch)["spec"]["template"]["spec"]["containers"][0]["env"]
    assert {"name": "LARKSPUR_HOME_REGION", "value": "us"} in settings
