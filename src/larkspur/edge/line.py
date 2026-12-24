"""A pretend long line: passes on whatever comes, only later. Encrypted things stay encrypted; the line can't read them.

Run by infra/edge/compose.yaml:  python -m larkspur.edge.line office:9443 hall:5020
"""
import logging
import sys
from functools import partial

import anyio
from anyio.abc import SocketStream

from larkspur.logs import setup_logging
from larkspur.settings import Settings

log = logging.getLogger(__name__)
LOST = (anyio.BrokenResourceError, anyio.ClosedResourceError)


async def carry(source: SocketStream, target: SocketStream, wait: float) -> None:
    try:
        async for piece in source:
            await anyio.sleep(wait)
            await target.send(piece)
        await target.send_eof()
    except LOST:
        await source.aclose()


async def pass_on(host: str, port: int, wait: float, near: SocketStream) -> None:
    """One call. Before the first word, "hello" goes there and back: that's how every TCP connection starts."""
    async with near:
        await anyio.sleep(2 * wait)
        try:
            far = await anyio.connect_tcp(host, port)
        except OSError:
            return
        async with far, anyio.create_task_group() as both:
            both.start_soon(carry, near, far, wait)
            both.start_soon(carry, far, near, wait)


async def main(ends: list[str]) -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    async with anyio.create_task_group() as lines:
        for end in ends:
            host, port = end.split(":")
            listener = await anyio.create_tcp_listener(local_host="0.0.0.0", local_port=int(port))
            lines.start_soon(listener.serve, partial(pass_on, host, int(port), settings.line_ms / 1000))
            log.info("the line to %s is %d ms long", end, settings.line_ms)


if __name__ == "__main__":
    anyio.run(main, sys.argv[1:])
