"""Play the machines: send the events of August 2026 to Kafka.

Run from the project folder:
  uv run python scripts/plant_events.py              the week of batch HV-0417, one event per second
  uv run python scripts/plant_events.py --flood      5,000 temperature readings, as fast as possible
"""
import argparse
from datetime import datetime, timedelta

import anyio
from aiokafka import AIOKafkaProducer

from larkspur.settings import Settings
from larkspur.stores.plant import TOPIC, PlantEvent

WEEK = [
    ("2026-08-03T08:10", "north", "info", "HV-0417", "line 2 starts with valve batch HV-0417"),
    ("2026-08-03T09:00", "south", "info", None, "120 sensors packed"),
    ("2026-08-04T13:40", "north", "warning", None, "33.8 degrees in hall 2"),
    ("2026-08-04T14:05", "north", "alarm", "HV-0417", "pressure test: 3 of 20 valves stay shut"),
    ("2026-08-04T14:20", "north", "alarm", "HV-0417", "line 2 stopped"),
    ("2026-08-05T09:00", "north", "alarm", "HV-0417", "batch HV-0417 taken out of stock"),
    ("2026-08-05T09:30", "south", "info", None, "135 sensors packed"),
    ("2026-08-11T07:30", "north", "info", "HV-0422", "line 2 starts again with valve batch HV-0422"),
]


async def main(flood: bool) -> None:
    producer = AIOKafkaProducer(bootstrap_servers=Settings().kafka_address)
    await producer.start()
    try:
        if flood:
            start = datetime(2026, 8, 12, 6)
            for i in range(5000):
                text = f"{20 + i % 12} degrees in hall 2"
                event = PlantEvent(time=start + timedelta(seconds=i), plant="north", kind="info", text=text)
                await producer.send(TOPIC, event.model_dump_json().encode(), key=b"north")
            await producer.flush()
            print("5,000 events sent")
            return
        for time, plant, kind, batch, text in WEEK:
            event = PlantEvent(time=time, plant=plant, kind=kind, batch=batch, text=text)
            # The key keeps the events of one plant in order.
            await producer.send_and_wait(TOPIC, event.model_dump_json().encode(), key=plant.encode())
            print(f"{time}  {plant:5}  {kind:7}  {text}", flush=True)
            await anyio.sleep(1)
    finally:
        await producer.stop()


parser = argparse.ArgumentParser(description="Send plant events to Kafka.")
parser.add_argument("--flood", action="store_true")
anyio.run(main, parser.parse_args().flood)
