"""Forgetting: every copy, an honest "not finished", and a receipt that nobody can change."""
import json

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat
from mcp import Client, MCPError

from larkspur.erasure import Folders, forget, mentions, notes, receipts, write_receipt
from larkspur.security.crypto import NoteLock
from larkspur.servers.dataroom import build_server


class PaperPlace:
    name, remains = "paper", "nothing"

    def __init__(self, copies: int, stubborn: bool = False) -> None:
        self.copies, self.stubborn = copies, stubborn

    def find(self, person):
        return self.copies

    def erase(self, person):
        self.copies = 1 if self.stubborn else 0


@pytest.fixture
def key(settings, tmp_path):
    key = Ed25519PrivateKey.generate()
    path = tmp_path / "seal.pem"
    path.write_bytes(key.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()))
    public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    (settings.compliance_dir / "audit-seal.pub").write_bytes(public)
    return path


@pytest.mark.anyio
async def test_the_letter_is_gone_for_every_client(settings):
    async with Client(build_server(settings)) as client:
        def letters(listed):
            return [str(one.uri) for one in listed.resources if "/letters/" in str(one.uri)]

        before = letters(await client.list_resources())
        steps = forget("P-3f9a", [Folders(settings.dataroom_dir)])
        after = letters(await client.list_resources())
        answer = await client.call_tool("read_document", {"document": "halvenwick/letters/p-3f9a"})
        with pytest.raises(MCPError) as error:
            await client.read_resource("dataroom://halvenwick/letters/p-3f9a")
    assert "Femke" not in str(error.value) and str(settings.dataroom_dir) not in str(error.value)
    assert len(after) == len(before) - 1 and answer.is_error
    assert (steps[0]["found"], steps[0]["left"]) == (1, 0)


def test_running_it_twice_does_no_harm(settings):
    place = Folders(settings.dataroom_dir)
    assert [forget("P-3f9a", [place])[0]["found"] for _ in range(2)] == [1, 0]


def test_a_copy_that_stays_is_not_a_success():
    with pytest.raises(RuntimeError, match="1 still there"):
        forget("P-3f9a", [PaperPlace(3, stubborn=True)])


def test_a_sleeping_store_stops_everything_before_it_starts():
    awake, asleep = PaperPlace(2), PaperPlace(1)
    asleep.find = lambda person: 1 / 0
    with pytest.raises(ZeroDivisionError):
        forget("P-3f9a", [awake, asleep])
    assert awake.copies == 2


def test_other_documents_with_the_name_are_named(settings):
    (settings.dataroom_dir / "shared/brief/notes.md").write_text("Call femke oosterdijk again.", encoding="utf-8")
    assert mentions("Femke Oosterdijk", settings.dataroom_dir)[-1].endswith("shared/brief/notes.md")
    assert mentions("", settings.dataroom_dir) == []


def test_locked_notes_are_searched_too(settings):
    lock = NoteLock(settings.notes_key.get_secret_value())
    settings.notes_dir.mkdir(exist_ok=True)
    for note, text in {"call": "Ask Femke Oosterdijk about the pumps", "tea": "Buy tea"}.items():
        (settings.notes_dir / f"{note}.enc").write_text(lock.lock(note, text), encoding="utf-8")
    (settings.notes_dir / "old.enc").write_text("nobody can open this one", encoding="utf-8")
    assert [path.rsplit("/", 1)[-1] for path in notes("Femke Oosterdijk", settings)] == ["call.enc", "old.enc"]


def test_a_receipt_can_be_checked_and_not_changed(settings, key):
    steps = forget("P-3f9a", [PaperPlace(2)])
    path = write_receipt(settings.compliance_dir, {"person": "P-3f9a", "steps": steps}, key)
    assert receipts(settings.compliance_dir)[0]["steps"][0]["found"] == 2
    assert write_receipt(settings.compliance_dir, {"person": "P-3f9a", "steps": []}, key).name == "p-3f9a-2.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"steps": []}))
    with pytest.raises(InvalidSignature):
        receipts(settings.compliance_dir)
