"""The servers behind the front door. We ask them for one caller at a time, with a fresh key for each."""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import anyio
import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import TextContent

from larkspur.middleware import RUN_ID
from larkspur.network import PORTS
from larkspur.security.auth import caller
from larkspur.security.context import CURRENT, PURPOSE
from larkspur.security.exchange import swap_token
from larkspur.security.tls import client_context
from larkspur.settings import Settings

log = logging.getLogger(__name__)
Question = tuple[str, dict[str, Any]]  # a tool, and its arguments


class Lake:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @asynccontextmanager
    async def open(self, name: str) -> AsyncIterator[Client]:
        """A connection to one server, for whoever is calling us right now."""
        who = caller()
        if who is None:
            raise ToolError("this only works with a token")
        # Their token was made for us and stays here. The server behind us gets a new one, about the same person.
        token = await swap_token(self.settings, who.token, f"{name}:read")
        async with (
            httpx2.AsyncClient(
                verify=client_context(self.settings), headers={"Authorization": f"Bearer {token}"}, timeout=10
            ) as http,
            Client(streamable_http_client(self.settings.lake_url.format(name=name, port=PORTS[name]), http_client=http)) as client,
        ):
            yield client

    async def ask(self, name: str, tool: str, arguments: dict[str, Any]) -> Any:
        """One question to one server. If it says no, its words are passed on."""
        async with self.open(name) as client:
            answer = await client.call_tool(tool, arguments, meta={PURPOSE: CURRENT.get().purpose, RUN_ID: CURRENT.get().run_id})
        if answer.is_error:
            words = " ".join(block.text for block in answer.content if isinstance(block, TextContent))
            raise ToolError(words.removeprefix(f"Error executing tool {tool}: "))
        found = answer.structured_content
        return found["result"] if set(found) == {"result"} else found  # lists come wrapped

    async def ask_all(self, questions: dict[str, Question]) -> tuple[dict[str, Any], dict[str, str]]:
        """Ask several servers at the same moment. Returns the answers, and who had none, with the reason."""
        found, missing = {}, {}

        async def one(name: str, tool: str, arguments: dict[str, Any]) -> None:
            try:
                with anyio.fail_after(self.settings.lake_seconds):
                    found[name] = await self.ask(name, tool, arguments)
            except ToolError as error:  # it said no, in words that are meant for the caller
                missing[name] = str(error)
            except Exception as error:  # one sleeping server must not take the others down with it
                log.warning("%s didn't answer: %s: %s", name, type(error).__name__, error)
                missing[name] = "no answer"

        async with anyio.create_task_group() as tasks:
            for name, (tool, arguments) in questions.items():
                tasks.start_soon(one, name, tool, arguments)
        return found, missing
