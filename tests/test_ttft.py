"""The stopwatch for the first word, with a model that speaks in pieces."""
from types import SimpleNamespace

import anyio
import pytest

from larkspur.perf.ttft import first_word


class SlowModel:
    """Thinks for a moment, says two words, and hands in its numbers."""

    async def chat(self, stream, **_):
        assert stream

        async def pieces():
            for text, done in (("", False), ("Two", False), (" words", False), ("", True)):
                await anyio.sleep(0.02)
                numbers = {"load_duration": 5e8, "prompt_eval_duration": 2e9, "eval_count": 2, "eval_duration": 1e9} if done else {}
                yield SimpleNamespace(message=SimpleNamespace(content=text, tool_calls=None), **numbers)

        return pieces()


@pytest.mark.anyio
async def test_the_clock_stops_at_the_first_word_and_not_at_the_first_piece():
    seen = await first_word(SlowModel(), "practice", [])
    assert 0.04 <= seen.first < seen.total
    assert (seen.loading, seen.reading, seen.tokens_per_second) == (0.5, 2.0, 2.0)
