"""The keeper of hall 2: reads every second, sums up, and sends the sums to the office whenever the line allows it.

Run by infra/edge/compose.yaml:  python -m larkspur.edge.keeper
"""
import logging
import time

import anyio
import httpx2

from larkspur.edge.diary import Diary, Summary
from larkspur.logs import setup_logging
from larkspur.security.tls import client_context
from larkspur.settings import Settings
from larkspur.stores.hall import HallStore, NoAnswer

log = logging.getLogger(__name__)


async def collect(settings: Settings, diary: Diary, hall: HallStore) -> None:
    """One reading per second. A silent controller costs us readings, and never the whole program."""
    start = time.time()
    while True:
        try:
            diary.note(time.time(), (await hall.read()).temperature)
        except NoAnswer:
            log.warning("the controller of hall 2 doesn't answer")
        if time.time() >= start + settings.edge_every:
            end = time.time()
            diary.sum_up(start, end)
            start = end
        await anyio.sleep(1)


async def deliver(diary: Diary, office: httpx2.AsyncClient) -> int:
    """Send what's waiting, one after the other. Only a confirmed summary counts as sent."""
    done = 0
    for summary in diary.waiting():
        await send(office, summary)
        diary.confirmed(summary.number)
        done += 1
    return done


async def send(office: httpx2.AsyncClient, summary: Summary) -> None:
    answer = await office.post("/summaries", content=summary.model_dump_json(), headers={"content-type": "application/json"})
    answer.raise_for_status()


async def keep_sending(settings: Settings, diary: Diary) -> None:
    online = True
    async with httpx2.AsyncClient(base_url=settings.office_url, verify=client_context(settings), timeout=5) as office:
        while True:
            try:
                await deliver(diary, office)
                if not online:
                    log.info("the line is back, and everything has been delivered")
                online = True
            except httpx2.HTTPError as error:
                if online:
                    log.warning("no way to the office (%s); we keep everything here", type(error).__name__)
                online = False
            await anyio.sleep(1)


async def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    diary = Diary(settings.edge_diary)
    async with anyio.create_task_group() as both:
        both.start_soon(collect, settings, diary, HallStore(settings))
        both.start_soon(keep_sending, settings, diary)


if __name__ == "__main__":
    anyio.run(main)
