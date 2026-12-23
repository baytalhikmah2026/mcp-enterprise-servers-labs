"""The box our servers travel in: what the Dockerfile promises, read without building anything."""
import re
from pathlib import Path

DOCKERFILE = Path("Dockerfile").read_text(encoding="utf-8")
STAGES = re.findall(r"^FROM (\S+)(?: AS (\S+))?$", DOCKERFILE, flags=re.MULTILINE)


def test_every_base_image_has_a_fingerprint():
    own = {name for _, name in STAGES}
    assert all(re.search(r"@sha256:[0-9a-f]{64}$", image) for image, _ in STAGES if image not in own)


def test_nobody_runs_as_root():
    last_stage = DOCKERFILE[DOCKERFILE.rindex("\nFROM ") :]
    users = re.findall(r"^USER (\d+):\d+$", last_stage, flags=re.MULTILINE)
    assert users and int(users[-1]) > 0


def test_the_box_has_no_shell():
    assert STAGES[-1][0].startswith("gcr.io/distroless/")
    last_stage = DOCKERFILE[DOCKERFILE.rindex("\nFROM ") :]
    assert "RUN" not in last_stage  # there is nothing in there that could run it


def test_only_named_files_get_in():
    rules = [line for line in Path(".dockerignore").read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
    assert rules[0] == "*"
    assert {rule[1:] for rule in rules if rule.startswith("!")} == {"pyproject.toml", "uv.lock", "README.md", "src"}
