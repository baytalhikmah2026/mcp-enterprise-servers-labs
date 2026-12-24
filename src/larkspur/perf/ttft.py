"""How long until the first word? A stopwatch for a model that answers in pieces."""
import time
from dataclasses import dataclass

from ollama import AsyncClient


@dataclass
class FirstWord:
    """One answer, and where its time went. All times are in seconds."""

    first: float  # from sending the question to the first piece of text: the time to first token (TTFT)
    total: float  # to the last piece
    loading: float  # bringing the model into memory
    reading: float  # reading the part of the question that it hadn't read before
    tokens_per_second: float  # how fast it writes, once it has started


async def first_word(llm: AsyncClient, model: str, messages: list[dict], words: int = 16, **options) -> FirstWord:
    """Ask, and stop the time when the first piece of text arrives."""
    started, first, last = time.perf_counter(), 0.0, None
    pieces = await llm.chat(
        model=model, messages=messages, stream=True, options={"temperature": 0, "num_predict": words}, **options
    )
    async for piece in pieces:
        if not first and (piece.message.content or piece.message.tool_calls):
            first = time.perf_counter() - started
        last = piece  # the last one brings Ollama's own numbers, in billionths of a second
    return FirstWord(
        first=first,
        total=time.perf_counter() - started,
        loading=(last.load_duration or 0) / 1e9,
        reading=(last.prompt_eval_duration or 0) / 1e9,
        tokens_per_second=(last.eval_count or 0) / ((last.eval_duration or 1) / 1e9),
    )
