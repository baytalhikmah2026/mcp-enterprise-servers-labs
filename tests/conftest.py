"""What every test can ask for: a copy of the data room, and a client connected to a fresh server."""
import base64
import os
import shutil
from pathlib import Path

import pytest
from mcp import Client

from paper_judge import judge

from larkspur.security.policy import Policy
from larkspur.servers.dataroom import build_server
from larkspur.settings import Settings


@pytest.fixture
def anyio_backend() -> str:
    """Run the async tests on asyncio, as the server does."""
    return "asyncio"


@pytest.fixture(autouse=True)
def paper_judge(monkeypatch):
    """Everyday tests don't need OPA. tests/test_policy.py makes sure that both judges say the same."""

    async def ask(self, question: dict) -> dict:
        return {"result": judge(question, self.folder)}

    monkeypatch.setattr(Policy, "ask", ask)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings that point at a throw-away copy, never at your real data room, notes or .env file."""
    shutil.copytree("dataroom", tmp_path / "dataroom")
    (tmp_path / "compliance").mkdir()
    for table in ("ai-uses.toml", "controls.toml"):
        shutil.copy(f"compliance/{table}", tmp_path / "compliance")
    return Settings(
        _env_file=None,
        dataroom_dir=tmp_path / "dataroom",
        notes_dir=tmp_path / "notes",
        outbox_dir=tmp_path / "outbox",
        audit_dir=tmp_path / "audit",
        compliance_dir=tmp_path / "compliance",
        notes_key=base64.b64encode(os.urandom(32)).decode(),
        index_pause_seconds=0,
        watch_seconds=0,
        valkey_url="",
        cache_url="",
        side="advisor",
        roles="advisor-lead",
        purpose="valuation",
        purposes="valuation,antitrust-review,recall-check",
    )


@pytest.fixture
async def client(settings: Settings):
    """A client connected to a new server inside this program: no second process, no network."""
    async with Client(build_server(settings), raise_exceptions=True) as connected:
        yield connected
