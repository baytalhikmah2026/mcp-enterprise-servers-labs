"""How often does the router choose the right server? 34 questions, of which six are for nobody.

Run from the project folder:  uv run python scripts/route_check.py [--mistakes]
"""
import json
import logging
import sys
import time
from pathlib import Path

import anyio

from larkspur.client.router import Router
from larkspur.settings import Settings

QUESTIONS = json.loads(Path("tests/data/routes.json").read_text(encoding="utf-8"))


async def main(mistakes: bool) -> None:
    settings = Settings()
    router = Router(settings)
    started = time.perf_counter()
    await router.learn()
    print(f"learned {sum(map(len, router.known.values()))} sentences in {time.perf_counter() - started:.1f} s")
    started = time.perf_counter()
    scored = [(one, await router.score(one["question"])) for one in QUESTIONS]
    print(f"one question takes {(time.perf_counter() - started) / len(QUESTIONS) * 1000:.0f} ms\n")

    print("min   right  two desks  wrong desk  sent away  strangers let in")
    for limit in (0.50, 0.55, 0.60, 0.65, 0.70, 0.75):
        settings.route_min_score = limit
        count = dict.fromkeys(("right", "two", "wrong", "away", "strangers"), 0)
        for one, scores in scored:
            servers = router.decide(scores).servers
            if not one["server"]:
                kind = "strangers" if servers else "right"
            elif not servers:
                kind = "away"
            elif one["server"] not in servers:
                kind = "wrong"
            else:
                kind = "right" if len(servers) == 1 else "two"
            count[kind] += 1
            if mistakes and limit == Settings().route_min_score and kind != "right":
                print(f"      {kind}: {one['question']} -> {dict(list(scores.items())[:2])}")
        print(f"{limit:.2f}  {count['right']:>5}  {count['two']:>9}  {count['wrong']:>10}  {count['away']:>9}  {count['strangers']:>16}")


logging.basicConfig(level=logging.ERROR)
anyio.run(main, "--mistakes" in sys.argv)
