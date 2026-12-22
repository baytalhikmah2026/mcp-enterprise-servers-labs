"""Read the ip-library folder, turn every paragraph into a vector, and store it.

Run from the project folder:  uv run python scripts/load_ip_library.py
"""
from pathlib import Path

import anyio

from larkspur.embeddings import Embedder
from larkspur.settings import Settings
from larkspur.stores.milvus import MilvusStore
from larkspur.stores.vectors import Passage

LIBRARY = Path("ip-library")


def paragraphs(path: Path) -> list[str]:
    """The paragraphs of a document, each with the title in front, so it makes sense by itself."""
    title, _, *rest = path.read_text(encoding="utf-8").strip().split("\n\n")
    return [f"{title.removeprefix('# ')}. {' '.join(text.split())}" for text in rest]


async def main() -> None:
    settings = Settings()
    texts = [(path, i, text) for path in sorted(LIBRARY.rglob("*.md")) for i, text in enumerate(paragraphs(path), 1)]
    vectors = await Embedder(settings).documents([text for _, _, text in texts])
    passages = []
    for (path, i, text), vector in zip(texts, vectors, strict=True):
        document = path.relative_to(LIBRARY).with_suffix("").as_posix()
        side = document.split("/")[0]  # the folder says whose it is
        passages.append(Passage(id=f"{document}#{i}", document=document, side=side, text=text, vector=vector))
    store = MilvusStore(settings)
    await store.create(dimensions=len(vectors[0]))
    await store.add(passages)
    await store.close()
    print(f"{len(passages)} passages from {len({p.document for p in passages})} documents, {len(vectors[0])} numbers each")


anyio.run(main)
