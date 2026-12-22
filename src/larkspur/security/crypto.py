"""Lock the analysts' notes before they reach the disk.

Two layers of keys: every note gets a data key of its own, and the master key locks the data keys.
"""
import base64
import binascii
import hashlib
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.keywrap import InvalidUnwrap, aes_key_unwrap, aes_key_wrap

VERSION = 1


class CannotOpen(ValueError):
    """The note was changed, or none of our keys fits."""


def parse_key(text: str) -> bytes | None:
    """The 32 random bytes behind the text in the settings, or None if it isn't such a key."""
    try:
        key = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        return None
    return key if len(key) == 32 else None


def key_id(key: bytes) -> str:
    """A short name for a key. It tells keys apart, and says nothing about the key itself."""
    return hashlib.sha256(key).hexdigest()[:8]


def to_text(data: bytes) -> str:
    return base64.b64encode(data).decode()


class NoteLock:
    """Locks with the current master key, and opens with the current one or the one before."""

    def __init__(self, current: str, old: str = "") -> None:
        key = parse_key(current)
        if key is None:
            raise SystemExit("LARKSPUR_NOTES_KEY is no key yet. Make one: uv run python scripts/rotate_notes_key.py")
        self.current = key_id(key)
        self.masters = {key_id(k): k for k in (key, parse_key(old)) if k}

    def lock(self, name: str, text: str) -> str:
        """The note as an envelope: safe to store, useless without the master key."""
        data_key = AESGCM.generate_key(bit_length=256)
        nonce = os.urandom(12)
        ciphertext = AESGCM(data_key).encrypt(nonce, text.encode(), self.label(name))
        envelope = {
            "v": VERSION,
            "kid": self.current,
            "nonce": to_text(nonce),
            "wrapped_key": to_text(aes_key_wrap(self.masters[self.current], data_key)),
            "ciphertext": to_text(ciphertext),
        }
        return json.dumps(envelope, indent=1) + "\n"

    def unlock(self, name: str, envelope: str) -> str:
        """The note's text, or CannotOpen if a single bit of it was changed."""
        try:
            parts = json.loads(envelope)
            nonce, ciphertext = base64.b64decode(parts["nonce"]), base64.b64decode(parts["ciphertext"])
            return AESGCM(self.data_key(parts)).decrypt(nonce, ciphertext, self.label(name)).decode()
        except (InvalidTag, InvalidUnwrap, KeyError, TypeError, ValueError) as error:
            raise CannotOpen(f"note {name!r} can't be opened ({type(error).__name__})") from None

    def rewrap(self, envelope: str) -> str:
        """Put the data key under the current master key. The note itself stays locked all the time."""
        parts = json.loads(envelope)
        parts["wrapped_key"] = to_text(aes_key_wrap(self.masters[self.current], self.data_key(parts)))
        parts["kid"] = self.current
        return json.dumps(parts, indent=1) + "\n"

    def data_key(self, parts: dict) -> bytes:
        return aes_key_unwrap(self.masters[parts["kid"]], base64.b64decode(parts["wrapped_key"]))

    @staticmethod
    def label(name: str) -> bytes:
        """Not secret, but sealed in: a note that is given another name no longer opens."""
        return f"larkspur-note:{VERSION}:{name}".encode()
