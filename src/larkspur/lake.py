"""The servers behind the front door. We ask them for one caller at a time, with a fresh key for each."""
import base64
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import anyio
import httpx2
from mcp import Client, MCPError
from mcp.client.streamable_http import streamable_http_client
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import TextContent

from larkspur.middleware import RUN_ID
from larkspur.network import PORTS
from larkspur.pool import OpenLines
from larkspur.security.attestation import PROOF
from larkspur.security.auth import caller
from larkspur.security.context import CURRENT, PURPOSE
from larkspur.security.exchange import KeyRing
from larkspur.settings import Settings

log = logging.getLogger(__name__)
Question = tuple[str, dict[str, Any]]  # a tool, and its arguments


class Lake:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.keys = KeyRing(settings)
        self.lines: dict[str, OpenLines] = {}

    def lines_to(self, name: str) -> OpenLines:
        """The open lines to one server: the same ones for everybody."""
        if name not in self.lines:
            self.lines[name] = OpenLines(self.settings, name)
        return self.lines[name]

    @asynccontextmanager
    async def open(self, name: str) -> AsyncIterator[Client]:
        """A connection to one server, for whoever is calling us right now."""
        who = caller()
        if who is None:
            raise ToolError("this only works with a token")
        # Their token was made for us and stays here. The server behind us gets a new one, about the same person.
        token = await self.keys.swap(who, f"{name}:read")
        lines = self.lines_to(name)
        async with (
            lines.place(),
            # The client is one person's envelope, with their token on it. Only the lines below it are shared.
            httpx2.AsyncClient(transport=lines, headers={"Authorization": f"Bearer {token}"}, timeout=10) as http,
            Client(streamable_http_client(self.settings.lake_url.format(name=name, port=PORTS[name]), http_client=http)) as client,
        ):
            yield client

    def slip(self) -> dict[str, Any]:
        """What goes along with every request: what it's for, which run it belongs to, and our own pass, if we have one."""
        slip: dict[str, Any] = {PURPOSE: CURRENT.get().purpose, RUN_ID: CURRENT.get().run_id}
        if self.settings.pass_file:
            try:
                slip[PROOF] = self.settings.pass_file.read_text()  # read every time: a new one comes every few minutes
            except OSError:
                log.warning("we have no pass to show")
        return slip

    async def fetch(self, name: str, address: str) -> bytes:
        """One file from one server, as it is."""
        async with self.open(name) as client:
            try:
                found = await client.read_resource(address, meta=self.slip(), cache_mode="bypass")
            except MCPError as error:
                found = error
        if isinstance(found, MCPError):  # hang up first, then pass the "no" on
            raise ToolError(str(found))
        return base64.b64decode(found.contents[0].blob)

    async def ask(self, name: str, tool: str, arguments: dict[str, Any]) -> Any:
        """One question to one server. If it says no, its words are passed on."""
        async with self.open(name) as client:
            answer = await client.call_tool(tool, arguments, meta=self.slip())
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
