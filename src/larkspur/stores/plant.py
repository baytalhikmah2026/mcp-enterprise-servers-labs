"""News from the plants. We listen to a Kafka topic all the time, and remember the last few events of each plant."""
import logging
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

import anyio
from aiokafka import AIOKafkaConsumer, TopicPartition
from aiokafka.errors import KafkaError
from pydantic import BaseModel, ValidationError

from larkspur.settings import Settings

log = logging.getLogger(__name__)
TOPIC = "plant.events"


class PlantEvent(BaseModel):
    """One message from a machine or a person at a plant."""

    time: datetime
    plant: Literal["north", "south"]
    kind: Literal["info", "warning", "alarm"]
    batch: str | None = None
    text: str


class PlantFeed:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.events: dict[str, deque[PlantEvent]] = defaultdict(lambda: deque(maxlen=50))  # the 51st pushes out the 1st
        self.alarms: dict[str, deque[PlantEvent]] = defaultdict(lambda: deque(maxlen=20))  # these have their own seats
        self.seen: dict[str, int] = defaultdict(int)
        self.changed: set[str] = set()  # plants with something new since the last announcement
        self.listeners = 0
        self.consumer: AIOKafkaConsumer | None = None
        self.ready = anyio.Event()  # set when we have heard everything that was on the tape before we came

    def take(self, event: PlantEvent) -> None:
        """Remember one event."""
        self.events[event.plant].append(event)
        if event.kind == "alarm":
            self.alarms[event.plant].append(event)
        self.seen[event.plant] += 1
        self.changed.add(event.plant)

    async def caught_up(self, seconds: float = 10) -> bool:
        """Wait until we know the whole story. False if we can't hear the plants right now."""
        try:
            with anyio.move_on_after(seconds):
                await self.ready.wait()
                if self.consumer:
                    await self.consumer.topics()  # is anybody still at the other end of the line?
                return True
        except KafkaError:
            pass
        return False

    async def listen(self) -> None:
        """Read the topic from its beginning, and then wait for more. Without a Kafka, try again every five seconds."""
        while True:
            self.ready = anyio.Event()  # a new line, and a new story to catch up with
            self.consumer = consumer = AIOKafkaConsumer(
                TOPIC,
                bootstrap_servers=self.settings.kafka_address,
                group_id=None,  # we're alone: every server that listens gets every event
                auto_offset_reset="earliest",
            )
            try:
                await consumer.start()
                self.events.clear()
                self.alarms.clear()
                self.seen.clear()
                ends = await consumer.end_offsets(consumer.assignment())
                behind = {partition: end for partition, end in ends.items() if end > 0}
                if not behind:
                    self.ready.set()
                async for message in consumer:
                    try:
                        self.take(PlantEvent.model_validate_json(message.value))
                    except ValidationError:
                        log.warning("skipped a message we can't read, at offset %d", message.offset)
                    if not self.ready.is_set():
                        partition = TopicPartition(message.topic, message.partition)
                        if message.offset + 1 >= behind.get(partition, 0):
                            behind.pop(partition, None)
                        if not behind:
                            self.ready.set()
            except KafkaError as error:
                log.warning("no news from the plants: %s", type(error).__name__)
            finally:
                await consumer.stop()
            await anyio.sleep(5)

    async def announce(self, tell: Callable[[str], Awaitable[None]]) -> None:
        """Tell our subscribers which plants have news: once per pause, however many events came in."""
        while True:
            await anyio.sleep(self.settings.plant_news_seconds or 0.001)
            changed, self.changed = self.changed, set()
            for plant in changed:
                await tell(plant)

    @asynccontextmanager
    async def running(self, tell: Callable[[str], Awaitable[None]]):
        """Listen and announce while anybody needs us. The second visitor finds everything running."""
        self.listeners += 1
        try:
            if self.listeners > 1:
                yield
                return
            async with anyio.create_task_group() as tasks:
                tasks.start_soon(self.listen)
                tasks.start_soon(self.announce, tell)
                yield
                tasks.cancel_scope.cancel()
        finally:
            self.listeners -= 1
