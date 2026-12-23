"""Forgetting a person: every place where copies can be, what was found there, and a signed receipt without a name.

A person decides, and a person runs it: scripts/forget.py. There is no tool for it, so no AI can start it.
"""
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import psycopg
from cryptography.hazmat.primitives.serialization import load_pem_private_key, load_pem_public_key
from dotenv import dotenv_values
from pydantic import SecretStr
from pymilvus import MilvusClient
from redis import Redis

from larkspur.security.crypto import CannotOpen, NoteLock
from larkspur.security.vault import DatabaseLogins
from larkspur.settings import SECRETS_FILE, Settings
from larkspur.stores.files import FileStore
from larkspur.stores.milvus import COLLECTION

SEAL_KEY = SECRETS_FILE.with_name("audit-seal.pem")


class Place(Protocol):
    name: str
    remains: str  # what stays for a while, even after we have deleted it

    def find(self, person: str) -> int:
        """How many copies are here now?"""

    def erase(self, person: str) -> None: ...


class Folders:
    """The letters themselves. The number of the person is the name of the file."""

    name = "folders"
    remains = "Git remembers old versions; backups, until they are overwritten"

    def __init__(self, *folders: Path) -> None:
        self.folders = folders

    def files(self, person: str) -> list[Path]:
        return [path for folder in self.folders for path in folder.rglob(f"{person.lower()}.*")]

    def find(self, person: str) -> int:
        return len(self.files(person))

    def erase(self, person: str) -> None:
        for path in self.files(person):
            path.unlink()


class Library:
    """The research library: a letter that was loaded for searching lives on as text and as numbers."""

    name = "library"
    remains = "the store marks the passages as deleted, and removes them from its disk when it tidies up"

    def __init__(self, settings: Settings) -> None:
        self.client = MilvusClient(uri=settings.milvus_url, timeout=5)

    def where(self, person: str) -> str:
        return f'document like "%/{person.lower()}"'  # the number was checked: letters and digits only

    def find(self, person: str) -> int:
        found = self.client.query(
            COLLECTION, filter=self.where(person), output_fields=["count(*)"], consistency_level="Strong"
        )
        return found[0]["count(*)"]

    def erase(self, person: str) -> None:
        self.client.delete(COLLECTION, filter=self.where(person))


class Files:
    """The file store. Only the loader's key may delete here."""

    name = "file store"
    remains = "the store frees the space on its disk later"

    def __init__(self, settings: Settings) -> None:
        secret = dotenv_values(SECRETS_FILE.with_name("s3-loader.env"))["LOADER_SECRET"]
        self.store = FileStore(settings.model_copy(update={"s3_key_id": "loader", "s3_secret": SecretStr(secret)}))

    def keys(self, person: str) -> list[str]:
        pages = self.store.client.get_paginator("list_objects_v2").paginate(Bucket=self.store.bucket)
        keys = [entry["Key"] for page in pages for entry in page.get("Contents", [])]
        return [key for key in keys if key.rsplit("/", 1)[-1].startswith(f"{person.lower()}.")]

    def find(self, person: str) -> int:
        return len(self.keys(person))

    def erase(self, person: str) -> None:
        for key in self.keys(person):
            self.store.client.delete_object(Bucket=self.store.bucket, Key=key)


class Shelf:
    """The cache. Nobody can tell who is in which jar, so all of them go. They fill up again by themselves."""

    name = "cache"
    remains = "nothing"

    def __init__(self, settings: Settings) -> None:
        self.valkey = Redis.from_url(settings.cache_url, socket_timeout=2)

    def find(self, person: str) -> int:
        return sum(1 for _ in self.valkey.scan_iter("cache:*"))

    def erase(self, person: str) -> None:
        for jar in self.valkey.scan_iter("cache:*"):
            self.valkey.unlink(jar)


class PhoneBook:
    """The table that links a number to a name. It goes last: while it's there, we can still look for the name."""

    name = "phone book"
    remains = "backups of the database, until they are overwritten"

    def __init__(self, settings: Settings) -> None:
        way_in = dotenv_values(SECRETS_FILE.with_name("eraser.env"))  # not the server's: a login of its own
        eraser = settings.model_copy(
            update={"vault_role_id": way_in["ROLE_ID"], "vault_secret_id": SecretStr(way_in["SECRET_ID"])}
        )
        user, password = DatabaseLogins(eraser, role="finance-eraser").fetch()
        self.database = psycopg.connect(settings.postgres_url, user=user, password=password, autocommit=True)

    def person(self, person: str) -> str:
        row = self.database.execute("SELECT name FROM finance.contacts WHERE person_id = %s", (person,)).fetchone()
        return row[0] if row else ""

    def find(self, person: str) -> int:
        return 1 if self.person(person) else 0

    def erase(self, person: str) -> None:
        self.database.execute("DELETE FROM finance.contacts WHERE person_id = %s", (person,))
        self.database.execute("VACUUM finance.contacts")  # the old version of the row goes, too


class Memories:
    """What the assistant remembers. A memory can hold the person's number or name, so we look for both."""

    name = "memories"
    remains = "backups of the database, until they are overwritten"
    WHERE = "WHERE strpos(lower(topic || ' ' || text), lower(%s)) > 0 OR strpos(lower(topic || ' ' || text), lower(%s)) > 0"

    def __init__(self, phone_book: PhoneBook) -> None:
        self.phone_book = phone_book  # it knows the name, and its login may delete here, too

    def words(self, person: str) -> tuple[str, str]:
        return person, self.phone_book.person(person) or person

    def find(self, person: str) -> int:
        return self.phone_book.database.execute(
            f"SELECT count(*) FROM memory.items {self.WHERE}", self.words(person)
        ).fetchone()[0]

    def erase(self, person: str) -> None:
        self.phone_book.database.execute(f"DELETE FROM memory.items {self.WHERE}", self.words(person))
        self.phone_book.database.execute("VACUUM memory.items")


def places(settings: Settings) -> list[Place]:
    """Every place that can hold a copy. A new store in this project needs a line in here."""
    folders = Folders(settings.dataroom_dir, Path("ip-library"), Path("deal-files"))
    phone_book = PhoneBook(settings)
    return [folders, Library(settings), Files(settings), Shelf(settings), Memories(phone_book), phone_book]


def mentions(name: str, *folders: Path) -> list[str]:
    """Other files in which the name still stands. A person has to read those."""
    files = [path for folder in folders for path in sorted(folder.rglob("*.*")) if path.suffix in (".md", ".txt", ".sql")]
    return [path.as_posix() for path in files if name and name.lower() in path.read_text(encoding="utf-8").lower()]


def notes(name: str, settings: Settings) -> list[str]:
    """The analysts' locked notes with this name in them, and the ones that nobody can open any more."""
    lock, found = NoteLock(settings.notes_key.get_secret_value(), settings.notes_key_old.get_secret_value()), []
    for path in sorted(settings.notes_dir.glob("*.enc")):
        try:
            text = lock.unlock(path.stem, path.read_text(encoding="utf-8"))
        except CannotOpen:
            text = name  # we can't know, so a person has to
        if name and name.lower() in text.lower():
            found.append(path.as_posix())
    return found


def forget(person: str, places: Sequence[Place], steps: list[dict] | None = None) -> list[dict]:
    """Count everywhere first: if a store sleeps, nothing has happened yet. Then erase, and count again."""
    counted = [place.find(person) for place in places]
    steps = [] if steps is None else steps  # the caller's own list still has the finished steps if one goes wrong
    for place, found in zip(places, counted, strict=True):
        if found:
            place.erase(person)
        left = place.find(person)
        steps.append({"place": place.name, "found": found, "left": left, "remains": place.remains if found else ""})
        if left:
            raise RuntimeError(f"{place.name}: {left} still there")
    return steps


def plain(receipt: dict) -> bytes:
    """What the signature covers: everything except itself."""
    return json.dumps({key: value for key, value in receipt.items() if key != "signature"}, sort_keys=True).encode()


def write_receipt(folder: Path, receipt: dict, key: Path = SEAL_KEY) -> Path:
    receipt["at"] = datetime.now(UTC).isoformat(timespec="seconds")
    receipt["signature"] = load_pem_private_key(key.read_bytes(), password=None).sign(plain(receipt)).hex()
    (folder / "erasures").mkdir(parents=True, exist_ok=True)
    number = len(list((folder / "erasures").glob(f"{receipt['person'].lower()}*.json"))) + 1  # never write over one
    path = folder / "erasures" / (receipt["person"].lower() + (f"-{number}" if number > 1 else "") + ".json")
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return path


def receipts(folder: Path) -> list[dict]:
    """Every receipt. One that somebody has changed stops everything with an InvalidSignature."""
    found = [json.loads(path.read_text(encoding="utf-8")) for path in sorted((folder / "erasures").glob("*.json"))]
    for receipt in found:
        key = load_pem_public_key((folder / "audit-seal.pub").read_bytes())
        key.verify(bytes.fromhex(receipt["signature"]), plain(receipt))
    return found
