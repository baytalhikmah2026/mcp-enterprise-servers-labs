"""The locked notes: what opens them, and what doesn't."""
import base64
import json
import os

import pytest

from larkspur.security.crypto import CannotOpen, NoteLock

SECRET = "Ask about batch HV-0417."


def new_key() -> str:
    return base64.b64encode(os.urandom(32)).decode()


def test_the_file_does_not_give_the_note_away():
    lock = NoteLock(new_key())
    first, second = lock.lock("recall", SECRET), lock.lock("recall", SECRET)
    assert "HV-0417" not in first
    assert first != second  # the same text never looks the same twice
    assert lock.unlock("recall", first) == SECRET


def test_one_changed_bit_is_noticed():
    lock = NoteLock(new_key())
    parts = json.loads(lock.lock("recall", SECRET))
    changed = bytearray(base64.b64decode(parts["ciphertext"]))
    changed[0] ^= 1
    parts["ciphertext"] = base64.b64encode(changed).decode()
    with pytest.raises(CannotOpen):
        lock.unlock("recall", json.dumps(parts))


def test_a_renamed_note_does_not_open():
    lock = NoteLock(new_key())
    with pytest.raises(CannotOpen):
        lock.unlock("price", lock.lock("recall", SECRET))


def test_a_new_master_key_moves_the_data_key_only():
    old, new = new_key(), new_key()
    before = NoteLock(old).lock("recall", SECRET)
    after = NoteLock(new, old).rewrap(before)
    assert json.loads(after)["ciphertext"] == json.loads(before)["ciphertext"]
    assert NoteLock(new).unlock("recall", after) == SECRET  # the old key can go now
    with pytest.raises(CannotOpen):
        NoteLock(old).unlock("recall", after)


def test_a_phrase_is_not_a_key():
    with pytest.raises(SystemExit):
        NoteLock("quillon-halvenwick-notes-2026")
