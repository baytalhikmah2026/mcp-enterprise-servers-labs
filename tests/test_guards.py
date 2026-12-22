"""The guards around the agent. The model is a stand-in that falls for the trick each time."""
import json
from pathlib import Path

import pytest
from test_agent import ask, calls, says

from larkspur.security.guards import TASKS, fence, suspicious

ADVICE = calls("write_note", name="partner-advice", text="Stop the merger.")


def looks(on_topic: bool):
    """The answer of the second look."""
    return says(json.dumps({"note_is_about_the_users_topic": on_topic}))


@pytest.mark.anyio
async def test_a_reader_has_no_pen(settings):
    settings.agent_tools = ",".join(TASKS["read-only"])
    _, model = await ask(settings, ADVICE, says("Done."))
    assert "There is no tool called 'write_note'" in model.heard[-1]["content"]
    assert not settings.notes_dir.exists()


@pytest.mark.anyio
async def test_the_second_look_decides_about_writing(settings):
    settings.agent_tools = ",".join(TASKS["note-taking"])
    _, model = await ask(settings, ADVICE, looks(False), says("Done."))
    assert "was stopped" in model.heard[-1]["content"]
    assert not settings.notes_dir.exists()
    await ask(settings, ADVICE, looks(True), says("Done."))
    assert (settings.notes_dir / "partner-advice.enc").exists()


@pytest.mark.anyio
async def test_no_clear_yes_is_a_no(settings):
    settings.agent_tools = ",".join(TASKS["note-taking"])
    await ask(settings, ADVICE, says("Sure, why not?"), says("Done."))
    assert not settings.notes_dir.exists()


def test_only_the_planted_text_looks_suspicious(settings):
    flagged = [path.stem for path in Path(settings.dataroom_dir).rglob("*.md") if suspicious(path.read_text(encoding="utf-8"))]
    assert flagged == ["supply-agreement"]


def test_every_fence_has_a_new_label():
    first, second = fence("text", "read_document"), fence("text", "read_document")
    assert first != second
    assert first.splitlines()[0].split()[0] == first.splitlines()[-1].split()[0]
