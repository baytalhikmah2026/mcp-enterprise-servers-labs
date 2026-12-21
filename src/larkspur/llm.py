"""The data room's AI model: Ollama running on this machine, never a paid cloud service.

Ask it something:  uv run python -m larkspur.llm "What is a data room?"
"""
import argparse
import asyncio

from ollama import AsyncClient

from larkspur.settings import Settings


def get_llm(settings: Settings | None = None) -> AsyncClient:
    """One place that knows where the model server lives (LARKSPUR_OLLAMA_HOST)."""
    settings = settings or Settings()
    return AsyncClient(host=settings.ollama_host)


async def ask(question: str, settings: Settings | None = None) -> tuple[str, float]:
    """Send one question to the chat model; return its answer and its speed in tokens per second."""
    settings = settings or Settings()
    response = await get_llm(settings).chat(
        model=settings.chat_model,
        messages=[{"role": "user", "content": question}],
        options={"temperature": 0},
    )
    seconds = (response.eval_duration or 0) / 1e9
    speed = (response.eval_count or 0) / seconds if seconds else 0.0
    return response.message.content or "", speed


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the data room's local model one question")
    parser.add_argument("question")
    args = parser.parse_args()
    settings = Settings()
    answer, speed = asyncio.run(ask(args.question, settings))
    print(answer)
    print(f"[{settings.chat_model}, {speed:.1f} tokens/s]")


if __name__ == "__main__":
    main()
