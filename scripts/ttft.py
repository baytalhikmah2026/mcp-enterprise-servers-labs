"""How long do we wait for the first word? The same model, in five situations.

Run from the project folder:  uv run python scripts/ttft.py
"""
from itertools import count
from pathlib import Path

import anyio

from larkspur.llm import get_llm
from larkspur.perf.stopwatch import percentile, this_computer
from larkspur.perf.ttft import first_word
from larkspur.settings import Settings

RUNS = 3
DOCUMENTS = "\n\n".join(
    Path(f"dataroom/{name}.md").read_text(encoding="utf-8")
    for name in ("halvenwick/contracts/supply-agreement", "shared/brief/deal-brief", "quillon/finance/q3-summary")
)
number = count(1)  # every question is a new one, so nothing is remembered by accident


def question() -> str:
    return f"Question {next(number)}: in one word, what is this deal about?"


def ask(*texts: str) -> list[dict]:
    return [{"role": "user", "content": "\n\n".join(texts)}]


async def main() -> None:
    settings = Settings()
    llm, model = get_llm(settings), settings.chat_model

    async def row(name: str, make, asleep: bool = False, warm: bool = False) -> None:
        if warm:
            await first_word(llm, model, make(), words=1)
        runs = []
        for _ in range(RUNS):
            if asleep:
                await llm.generate(model=model, keep_alive=0)  # out of memory with it
            runs.append(await first_word(llm, model, make()))

        def middle(value: str) -> float:
            return percentile([getattr(run, value) for run in runs], 50)

        print(f"{name:42}{middle('first'):7.1f}{middle('loading'):9.1f}{middle('reading'):9.1f}{middle('tokens_per_second'):10.1f}")

    print(f"{this_computer()}\n{model}, the middle one of {RUNS} runs, in seconds.\n")
    print(f"{'':42}{'first':>7}{'loading':>9}{'reading':>9}{'tokens/s':>10}")
    await row("a short question, the model is asleep", lambda: ask(question()), asleep=True)
    await row("a short question, the model is awake", lambda: ask(question()))
    await row("three documents, never seen before", lambda: ask(f"Case {next(number)}.", DOCUMENTS, question()))
    await row("the same documents, another question", lambda: ask(DOCUMENTS, question()), warm=True)
    await row("the question first, then the documents", lambda: ask(question(), DOCUMENTS))


anyio.run(main)
