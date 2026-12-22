"""The library in Pinecone, a vector database that somebody else runs for you, in their cloud."""
from collections.abc import Sequence

from pinecone import AsyncPinecone

from larkspur.settings import Settings
from larkspur.stores.vectors import Hit, Passage, visible

NAMESPACE = "ip"


class PineconeStore:
    def __init__(self, settings: Settings) -> None:
        self.client = AsyncPinecone(api_key=settings.pinecone_api_key.get_secret_value())
        self.host = settings.pinecone_host
        self.index = None

    async def documents(self):
        if self.index is None:
            self.index = await self.client.index(host=self.host)
        return self.index.documents

    async def add(self, passages: Sequence[Passage]) -> None:
        documents = [{"_id": p.id, **p.model_dump(exclude={"id"})} for p in passages]
        await (await self.documents()).upsert(namespace=NAMESPACE, documents=documents)

    async def search(self, side: str, vector: list[float], limit: int) -> list[Hit]:
        found = await (await self.documents()).search(
            namespace=NAMESPACE,
            top_k=limit,
            score_by=[{"type": "dense_vector", "field": "vector", "values": vector}],
            filter={"side": {"$in": visible(side)}},
            include_fields=["document", "text"],
        )
        return [
            Hit(document=match.get("document", match.id), text=match.get("text", ""), score=round(match.score, 3))
            for match in found.matches
        ]

    async def delete(self, document: str) -> None:
        await (await self.documents()).delete(namespace=NAMESPACE, filter={"document": {"$eq": document}})

    async def close(self) -> None:
        await self.client.close()
