"""The list of what goes and what stays has to be complete, and the page has to notice every change."""
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, "scripts")
from baseline import differences  # noqa: E402

RESET = Path("scripts/reset.sh").read_text(encoding="utf-8")
GOES = set(re.search(r"^GOES=\((.+)\)$", RESET, re.MULTILINE)[1].split())
STAYS = set(re.findall(r'^  "(c5-[a-z-]+)\|', RESET, re.MULTILINE))


def test_every_volume_is_on_exactly_one_list():
    """A new store without a decision would be forgotten, or worse: emptied by accident."""
    compose = yaml.safe_load(Path("infra/compose/compose.yaml").read_text(encoding="utf-8"))
    assert GOES | STAYS == set(compose["volumes"])
    assert not GOES & STAYS


def test_no_script_of_ours_clears_what_belongs_to_others():
    for script in Path("scripts").glob("*.sh"):
        assert not re.search(r"docker (system|volume|container|image) prune", script.read_text(encoding="utf-8")), script


def test_the_page_notices_a_change_something_new_and_something_lost():
    before = {"files": {"policies": "aaa", "src": "bbb"}, "data": {"rows": 3}}
    now = {"files": {"policies": "ccc", "infra": "ddd"}, "data": {"rows": 3}}
    assert differences(before, before) == []
    assert differences(before, now) == [
        "files: infra  was not there, is ddd",
        "files: policies  was aaa, is ccc",
        "files: src  was bbb, is not there",
    ]
