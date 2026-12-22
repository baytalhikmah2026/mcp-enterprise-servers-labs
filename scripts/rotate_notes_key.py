"""Make a new master key for the notes, and put every note under it.

Run from the project folder:  uv run python scripts/rotate_notes_key.py
Then restart the data room, so that it reads the new key.
"""
import base64
import os
from pathlib import Path

from larkspur.security.crypto import NoteLock, parse_key
from larkspur.settings import SECRETS_FILE, Settings

NAMES = ("LARKSPUR_NOTES_KEY=", "LARKSPUR_NOTES_KEY_OLD=")


def replace_file(path: Path, text: str) -> None:
    """Write a new file and swap it in, so there's never a half-written one."""
    new = path.with_name(path.name + ".new")
    new.touch(mode=0o600)
    new.write_text(text, encoding="utf-8")
    new.replace(path)


def rewrap_all(notes: Path, lock: NoteLock) -> int:
    envelopes = sorted(notes.glob("*.enc"))
    for path in envelopes:
        envelope = path.read_text(encoding="utf-8")
        lock.unlock(path.stem, envelope)  # stops here if a note can't be opened: no key is thrown away
        replace_file(path, lock.rewrap(envelope))
    return len(envelopes)


def main() -> None:
    settings = Settings()
    notes = settings.notes_dir
    current = settings.notes_key.get_secret_value()
    if parse_key(current):  # finish what an interrupted run may have left, before the oldest key goes
        rewrap_all(notes, NoteLock(current, settings.notes_key_old.get_secret_value()))
    else:
        current = ""

    fresh = base64.b64encode(os.urandom(32)).decode()
    lines = SECRETS_FILE.read_text(encoding="utf-8").splitlines() if SECRETS_FILE.exists() else []
    lines = [line for line in lines if not line.startswith(NAMES)]
    lines += [NAMES[0] + fresh, NAMES[1] + current]
    SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    replace_file(SECRETS_FILE, "\n".join(lines) + "\n")

    lock = NoteLock(fresh, current)
    print(f"new key {lock.current}, {rewrap_all(notes, lock)} note(s) moved to it")

    for plain in sorted(notes.glob("*.md")):  # notes from before Lab 28
        locked = plain.with_suffix(".enc")
        if locked.exists():
            print(f"left alone: {plain.name}, because {locked.name} exists already")
            continue
        text = plain.read_text(encoding="utf-8")
        replace_file(locked, lock.lock(plain.stem, text))
        if lock.unlock(plain.stem, locked.read_text(encoding="utf-8")) == text:
            plain.unlink()
            print(f"locked {plain.name}")


main()
