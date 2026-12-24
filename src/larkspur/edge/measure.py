"""How long does one look at the thermometer take from here? Fifty looks, one after the other.

  docker compose -f infra/edge/compose.yaml exec edge python -m larkspur.edge.measure      next to the hall
  docker compose -f infra/edge/compose.yaml exec office python -m larkspur.edge.measure    from the office
"""
import statistics
import time

import anyio

from larkspur.settings import Settings
from larkspur.stores.hall import HallStore, NoAnswer


async def main() -> None:
    hall, times = HallStore(Settings()), []
    for _ in range(50):
        start = time.perf_counter()
        try:
            await hall.read()
        except NoAnswer:
            raise SystemExit("no answer: the line is dead") from None
        times.append((time.perf_counter() - start) * 1000)
    print(f"one look at the thermometer: {statistics.median(times):.0f} ms, the slowest {max(times):.0f} ms")


if __name__ == "__main__":
    anyio.run(main)
