"""One page about the house as it stands: which rules, which images, which models, which data.

Run from the project folder, with the systems awake (scripts/fill.sh):
  uv run python scripts/baseline.py           write the page: compliance/baseline.json
  uv run python scripts/baseline.py --check   look again, and show only what's different
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import anyio
import httpx2
from pymilvus import AsyncMilvusClient

from larkspur import __version__
from larkspur.settings import SECRETS_FILE, Settings
from larkspur.stores.files import FileStore
from larkspur.stores.milvus import COLLECTION

PAGE = Path("compliance/baseline.json")
PLACES = ["uv.lock", "Dockerfile", "src", "policies", "infra", "dataroom", "ip-library", "deal-files"]
COMPOSE = ["docker", "compose", "-f", "infra/compose/compose.yaml", "--profile", "*"]
INSIDE = "{{json .RootFS.Layers}} {{.Config.User}} {{json .Config.Env}} {{json .Config.Entrypoint}}"  # what an image is made of
TABLES = ["figures", "batches", "deliveries"]


def run(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8").stdout.strip()


def fingerprint(place: str) -> str:
    """One short number for a whole folder. Only files that Git knows: the others are made fresh every day."""
    whole = hashlib.sha256()
    for name in sorted(run("git", "ls-files", place).splitlines()):
        if Path(name).exists():  # somebody may have deleted it; then the number changes, too
            whole.update(f"{name} {hashlib.sha256(Path(name).read_bytes()).hexdigest()}\n".encode())
    return whole.hexdigest()[:16]


def images() -> dict[str, str]:
    """The images by what's inside them. A tag can point to something else tomorrow, and an ID changes with every build."""
    names = sorted(set(run(*COMPOSE, "config", "--images").splitlines()))
    inside = {name: run("docker", "image", "inspect", name, "--format", INSIDE) for name in names}
    return {name: hashlib.sha256(found.encode()).hexdigest()[:16] if found else "not here" for name, found in inside.items()}


async def models(settings: Settings) -> dict[str, str]:
    async with httpx2.AsyncClient() as http:
        found = (await http.get(f"{settings.ollama_host}/api/tags")).json()["models"]
    return {model["name"]: model["digest"][:16] for model in found}


async def data(settings: Settings) -> dict[str, int]:
    """How much is in each store. Counting doesn't open anything."""
    count = "SELECT count(*) FROM finance."
    rows = {f"finance.{name}": int(run("docker", "exec", "c5-postgres", "psql", "-U", "postgres", "-d", "larkspur", "-Atc", count + name) or 0)
            for name in TABLES}
    library = AsyncMilvusClient(uri=settings.milvus_url)
    found = await library.query(COLLECTION, output_fields=["count(*)"], consistency_level="Strong")
    await library.close()
    secret = re.search(r"LOADER_SECRET=(\w+)", SECRETS_FILE.with_name("s3-loader.env").read_text())[1]
    store = FileStore(settings.model_copy(update={"s3_key_id": "loader", "s3_secret": type(settings.s3_secret)(secret)}))
    return rows | {"passages in the library": found[0]["count(*)"],
                   "files in the store": store.client.list_objects_v2(Bucket=store.bucket)["KeyCount"]}


async def look(settings: Settings) -> dict[str, dict]:
    return {
        "we": {"version": __version__, "docker": run("docker", "version", "--format", "{{.Server.Version}}"), "uv": run("uv", "--version").split()[1]},
        "files": {place: fingerprint(place) for place in PLACES},
        "images": images(),
        "models": await models(settings),
        "data": await data(settings),
    }


def differences(before: dict[str, dict], now: dict[str, dict]) -> list[str]:
    """Every line that isn't the same any more, with both values."""
    lines = []
    for part in before | now:
        old, new = before.get(part, {}), now.get(part, {})
        lines += [f"{part}: {name}  was {old.get(name, 'not there')}, is {new.get(name, 'not there')}"
                  for name in sorted(old | new) if old.get(name) != new.get(name)]
    return lines


def main() -> None:
    now = anyio.run(look, Settings())
    if "--check" not in sys.argv:
        PAGE.write_text(json.dumps(now, indent=2) + "\n", encoding="utf-8")
        print(f"Written: {PAGE}")
        print("  " + ", ".join(f"{len(part)} {name}" for name, part in now.items() if name != "we"))
        return
    changed = differences(json.loads(PAGE.read_text(encoding="utf-8")), now)
    print("\n".join(changed) or "Everything is as it was on the page.")
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
