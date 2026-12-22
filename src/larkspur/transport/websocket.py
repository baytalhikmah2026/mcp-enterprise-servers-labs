"""Our own bridge: MCP over a WebSocket. It isn't part of the MCP standard, so both ends have to be ours.

The rules of this bridge: one message per text frame, a checked token before the door opens, and when the
token runs out, the bridge hangs up. Then everything that was still running for it ends, too.
One thing is missing: the rate limit counts web requests, and not the messages on an open line.
"""
import ssl
import time
from collections.abc import AsyncIterable, AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

import anyio
from mcp.server import MCPServer
from mcp.shared.message import SessionMessage
from mcp.types import jsonrpc_message_adapter
from pydantic import ValidationError
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocket
from websockets.asyncio.client import connect

from larkspur.security.auth import caller
from larkspur.settings import Settings, comma_list


@asynccontextmanager
async def mail(incoming: AsyncIterable[str], send: Callable[[str], Awaitable[None]]) -> AsyncIterator[tuple]:
    """Two pipes, one for each direction. This is all that MCP wants from a transport, on either end."""
    inbox, read = anyio.create_memory_object_stream[SessionMessage | Exception](0)
    write, outbox = anyio.create_memory_object_stream[SessionMessage](0)

    async def receiving() -> None:
        async with inbox:
            async for text in incoming:
                try:
                    await inbox.send(SessionMessage(jsonrpc_message_adapter.validate_json(text, by_name=False)))
                except ValidationError as error:
                    await inbox.send(error)

    async def sending() -> None:
        async with outbox:
            async for item in outbox:
                await send(item.message.model_dump_json(by_alias=True, exclude_unset=True))

    async with anyio.create_task_group() as tasks:
        tasks.start_soon(receiving)
        tasks.start_soon(sending)
        try:
            yield read, write
        finally:
            tasks.cancel_scope.cancel()


def websocket_route(mcp: MCPServer, settings: Settings, scope: str) -> WebSocketRoute:
    """The server's end, at /ws."""
    origins = comma_list(settings.allowed_origins)
    server = mcp._lowlevel_server  # a private name: the SDK has no public door for other transports yet

    async def serve(socket: WebSocket) -> None:
        who, origin = caller(), socket.headers.get("origin")
        if who is None or scope not in who.scopes or (origin and origin not in origins):
            await socket.close()  # before accept(): the caller gets a plain 403
            return
        await socket.accept()
        with anyio.move_on_after((who.expires_at or 0) - time.time()) as clock:
            async with mail(socket.iter_text(), socket.send_text) as (read, write):
                await server.run(read, write, server.create_initialization_options())
        if clock.cancelled_caught:
            await socket.close(1008, "the token has run out")

    return WebSocketRoute("/ws", serve)


@asynccontextmanager
async def websocket_client(address: str, tls: ssl.SSLContext, token: str) -> AsyncIterator[tuple]:
    """The client's end. Hand it to Client(...), like any other transport."""
    headers = {"Authorization": f"Bearer {token}"}
    async with connect(address, ssl=tls, additional_headers=headers, max_size=2**20) as socket:
        async with mail(socket, socket.send) as streams:
            yield streams
