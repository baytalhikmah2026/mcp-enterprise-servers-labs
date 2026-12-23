"""What our Kubernetes files promise, read without a cluster."""
from pathlib import Path

import yaml

FILES = sorted(Path("infra/k8s").rglob("*.yaml"))
THINGS = [thing for file in FILES for thing in yaml.safe_load_all(file.read_text(encoding="utf-8"))]
PODS = {thing["metadata"]["name"]: thing["spec"]["template"]["spec"] for thing in THINGS if thing["kind"] == "Deployment"}


def test_no_program_has_more_rights_than_it_needs():
    for name, pod in PODS.items():
        assert pod["securityContext"]["runAsNonRoot"], name
        for box in pod["containers"] + pod.get("initContainers", []):
            rights = box["securityContext"]
            assert rights["capabilities"]["drop"] == ["ALL"] and not rights["allowPrivilegeEscalation"], (name, box["name"])
            assert box["resources"]["limits"]["memory"], (name, box["name"])


def test_no_password_in_the_files():
    assert "Secret" not in {thing["kind"] for thing in THINGS}


def test_every_call_goes_to_exactly_one_house():
    route = next(thing for thing in THINGS if thing["kind"] == "HTTPRoute")
    houses = {house["name"]: house["weight"] for house in route["spec"]["rules"][-1]["backendRefs"]}
    assert houses.keys() == {"dataroom-blue", "dataroom-green"} and sum(houses.values()) == 100
