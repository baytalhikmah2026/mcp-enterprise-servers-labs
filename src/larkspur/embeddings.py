"""Texts become points in space. The model runs on this machine, so no sentence leaves the building."""
from ollama import AsyncClient

from larkspur.llm import get_llm
from larkspur.settings import Settings


class Embedder:
    """nomic-embed-text wants to know what it is reading, so each text gets a word in front."""

    def __init__(self, settings: Settings, llm: AsyncClient | None = None) -> None:
        self.model = settings.embed_model
        self.llm = llm or get_llm(settings)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        answer = await self.llm.embed(model=self.model, input=texts)
        return [list(vector) for vector in answer.embeddings]

    async def documents(self, texts: list[str]) -> list[list[float]]:
        return await self.embed([f"search_document: {text}" for text in texts])

    async def question(self, text: str) -> list[float]:
        return (await self.embed([f"search_query: {text}"]))[0]
