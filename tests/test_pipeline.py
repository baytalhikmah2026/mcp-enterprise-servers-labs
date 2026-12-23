"""What our pipeline promises: it runs only what we've checked, with as few rights as possible."""
import re
from pathlib import Path

TEXT = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_every_action_is_pinned_to_one_exact_version():
    actions = re.findall(r"uses: \S+@(\S+)", TEXT)
    assert actions and all(re.fullmatch(r"[0-9a-f]{40}", version) for version in actions)


def test_the_machine_may_only_read():
    assert "permissions:\n  contents: read" in TEXT
    assert ": write" not in TEXT and "pull_request_target" not in TEXT
