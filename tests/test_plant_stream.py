"""The plants' news, without a Kafka, and our WebSocket bridge, without a network."""
from datetime import datetime

import anyio
import pytest
from mcp import Client, MCPError

from larkspur.servers.plant_stream import build_server
from larkspur.stores.plant import PlantEvent, PlantFeed
from larkspur.transport.websocket import mail


def event(text: str, kind: str = "info") -> PlantEvent:
    return PlantEvent(time=datetime(2026, 8, 4, 14), plant="north", kind=kind, text=text)


class QuietFeed(PlantFeed):
    async def listen(self) -> None:
        """No Kafka in here: the test puts events in by hand."""
        self.ready.set()


@pytest.fixture
def feed(settings):
    settings.side, settings.plant_news_seconds = "advisor", 0.05
    return QuietFeed(settings)


def test_only_the_last_events_are_kept(feed):
    for i in range(60):
        feed.take(event(f"number {i}"))
    assert len(feed.events["north"]) == 50
    assert feed.seen["north"] == 60


def test_a_flood_does_not_wash_the_alarm_away(feed):
    feed.take(event("valves stay shut", "alarm"))
    for i in range(500):
        feed.take(event(f"{i} degrees"))
    assert feed.alarms["north"][0].text == "valves stay shut"


@pytest.mark.anyio
async def test_many_events_make_one_announcement(settings, feed):
    async with Client(build_server(settings, feed=feed)) as client:
        async with client.listen(resource_subscriptions=["plant://north/latest"]) as news:
            for i in range(500):
                feed.take(event(f"number {i}"))
            await anext(aiter(news))
            state = (await client.read_resource("plant://north/latest")).contents[0].text
            assert "500 events" in state and "number 499" in state
            with anyio.move_on_after(0.3) as waiting:
                await anext(aiter(news))
            assert waiting.cancelled_caught  # nothing more to say


@pytest.mark.anyio
async def test_quillon_hears_nothing(settings, feed):
    settings.side = "quillon"
    async with Client(build_server(settings, feed=feed)) as client:
        assert (await client.call_tool("plant_events", {"plant": "north"})).is_error
        with pytest.raises(MCPError):  # and no tap on the shoulder either
            async with client.listen(resource_subscriptions=["plant://north/latest"]):
                pass


@pytest.mark.anyio
async def test_the_bridge_carries_a_whole_conversation(settings, feed):
    """Two pipes of plain text stand in for the socket."""
    feed.take(event("valves stay shut", "alarm"))
    server = build_server(settings, feed=feed)._lowlevel_server
    to_server, at_server = anyio.create_memory_object_stream[str](10)
    to_client, at_client = anyio.create_memory_object_stream[str](10)
    async with mail(at_server, to_client.send) as (read, write), anyio.create_task_group() as tasks:
        tasks.start_soon(server.run, read, write, server.create_initialization_options())
        async with Client(mail(at_client, to_server.send)) as client:
            answer = await client.call_tool("plant_events", {"plant": "north", "kind": "alarm"})
        tasks.cancel_scope.cancel()
    assert answer.structured_content["result"][0]["text"] == "valves stay shut"
