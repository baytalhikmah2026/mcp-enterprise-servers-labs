"""The library in Milvus, a database made for millions of vectors. It runs on your own machine."""
from collections.abc import Sequence

from pymilvus import AsyncMilvusClient, DataType

from larkspur.settings import Settings
from larkspur.stores.vectors import Hit, Passage, visible

COLLECTION = "ip_passages"


class MilvusStore:
    def __init__(self, settings: Settings) -> None:
        self.client = AsyncMilvusClient(uri=settings.milvus_url)

    async def create(self, dimensions: int) -> None:
        """Start with an empty collection, whose vectors have this many numbers."""
        if await self.client.has_collection(COLLECTION):
            await self.client.drop_collection(COLLECTION)
        schema = self.client.create_schema()
        schema.add_field("id", DataType.VARCHAR, max_length=200, is_primary=True)
        schema.add_field("document", DataType.VARCHAR, max_length=200)
        schema.add_field("side", DataType.VARCHAR, max_length=20)
        schema.add_field("text", DataType.VARCHAR, max_length=4000)
        schema.add_field("vector", DataType.FLOAT_VECTOR, dim=dimensions)
        index = self.client.prepare_index_params()
        index.add_index("vector", index_type="AUTOINDEX", metric_type="COSINE")
        await self.client.create_collection(COLLECTION, schema=schema, index_params=index)

    async def add(self, passages: Sequence[Passage]) -> None:
        await self.client.upsert(COLLECTION, [passage.model_dump() for passage in passages])

    async def search(self, side: str, vector: list[float], limit: int) -> list[Hit]:
        found = await self.client.search(
            COLLECTION,
            data=[vector],
            limit=limit,
            filter="side in {sides}",  # a parameter, just like in SQL
            filter_params={"sides": visible(side)},
            output_fields=["document", "text"],
            consistency_level="Strong",  # see everything that was added a moment ago
        )
        return [Hit(**hit["entity"], score=round(hit["distance"], 3)) for hit in found[0]]

    async def delete(self, document: str) -> None:
        await self.client.delete(COLLECTION, filter="document == {document}", filter_params={"document": document})

    async def close(self) -> None:
        await self.client.close()
