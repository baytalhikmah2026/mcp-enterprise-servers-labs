"""The goals for an emergency, and the promise that a backup doesn't live forever."""
import re
import tomllib
from pathlib import Path

GOALS = tomllib.loads(Path("infra/drill.toml").read_text(encoding="utf-8"))
SCRIPT = Path("scripts/backup.sh").read_text(encoding="utf-8")
COMPOSE = Path("infra/compose/compose.yaml").read_text(encoding="utf-8")


def test_every_goal_has_a_reason():
    for name, goal in GOALS.items():
        assert goal["rto"] > 0 and goal["rpo"] > 0 and goal["why"], name


def test_the_diary_can_keep_the_promise():
    """If a page only leaves the house every ten minutes, nobody can promise to lose two at most."""
    seconds = int(re.search(r"archive_timeout=(\d+)", COMPOSE)[1])
    assert seconds < GOALS["database"]["rpo"] * 60


def test_backups_and_diary_are_thrown_away_after_the_same_time():
    assert re.findall(r"-mtime \+(\d+)", SCRIPT) == ["7", "7"]
