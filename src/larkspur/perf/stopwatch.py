"""One stopwatch for every measurement, so that we always count in the same way."""
import math
import os
import platform
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import anyio


def percentile(values: list[float], percent: float) -> float:
    """The value that `percent` of all runs stayed at or below. It's always a real run, never something in between."""
    return sorted(values)[max(math.ceil(percent / 100 * len(values)), 1) - 1]


@dataclass
class Times:
    """What came out of several runs, in seconds."""

    runs: list[float]

    @property
    def median(self) -> float:
        return percentile(self.runs, 50)

    @property
    def p95(self) -> float:
        return percentile(self.runs, 95)

    @property
    def p99(self) -> float:
        return percentile(self.runs, 99)


def measure(work: Callable[[], object], runs: int = 5, before: Callable[[], object] | None = None) -> Times:
    """Do the same work several times. What happens in `before` isn't timed."""
    seconds = []
    for _ in range(runs):
        if before:
            before()
        started = time.perf_counter()
        work()
        seconds.append(time.perf_counter() - started)
    return Times(seconds)


async def measure_async(work: Callable[[], Awaitable], runs: int = 5, pause: float = 0) -> Times:
    """The same for work that waits, such as a question to a server. One after the other; the pause between them isn't timed."""
    seconds = []
    for _ in range(runs):
        started = time.perf_counter()
        await work()
        seconds.append(time.perf_counter() - started)
        await anyio.sleep(pause)
    return Times(seconds)


def this_computer() -> str:
    """Goes above every table: a number without its computer is worth nothing."""
    return f"{platform.system()} {platform.machine()}, {os.cpu_count()} processor cores, Python {platform.python_version()}"
