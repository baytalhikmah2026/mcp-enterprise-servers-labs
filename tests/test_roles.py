"""Roles: who sees and uses which tool. Whatever is not in the table is for nobody."""
import json
from importlib import import_module
from pathlib import Path

import pytest
from mcp import Client
from starlette.testclient import TestClient
from test_auth import token, verifier  # noqa: F401  (a fixture from there)
from test_http import call_tool

from larkspur.client.agent import result_text
from larkspur.servers.dataroom import build_server
from larkspur.servers.http import create_app

SERVERS = [
    "dataroom", "finance", "ip_library", "blobs", "graph", "plant_stream", "overview", "gateway", "memory", "numbers_desk",
    "sealed_desk", "market_wire", "fhir_trials", "contracts", "soc_logs", "inventory", "plant_control", "edge", "research",
]


@pytest.mark.anyio
async def test_the_table_knows_exactly_the_tools_we_have(settings):
    ours = set()
    for name in SERVERS:
        server = import_module(f"larkspur.servers.{name}").build_server(settings)
        ours |= {tool.name for tool in await server.list_tools()}
    assert ours == set(json.loads(Path("policies/data.json").read_text(encoding="utf-8"))["tools"])


async def tools_for(settings, roles: str) -> set[str]:
    async with Client(build_server(settings.model_copy(update={"roles": roles}))) as client:
        found = await client.list_tools()
        assert found.cache_scope == "private"
        return {tool.name for tool in found.tools}


@pytest.mark.anyio
async def test_everybody_sees_their_own_list(settings):
    staff, team = await tools_for(settings, "quillon-staff"), await tools_for(settings, "clean-team")
    assert "read_document" in staff and "write_note" not in staff
    assert team - staff == {
        "write_note", "read_note", "index_room", "start_indexing", "job_status", "start_report", "partner_filing",
        "share_document",
    }


@pytest.mark.anyio
async def test_calling_a_tool_that_was_not_shown(settings):
    async with Client(build_server(settings.model_copy(update={"roles": "quillon-staff"}))) as client:
        answer = await client.call_tool("write_note", {"name": "hello", "text": "I was here."})
    assert answer.is_error and "your role doesn't include" in result_text(answer)
    assert not settings.notes_dir.exists()


@pytest.mark.anyio
async def test_a_tool_that_nobody_put_in_the_table(settings, tmp_path):
    table = json.loads(Path("policies/data.json").read_text(encoding="utf-8"))
    del table["tools"]["read_document"]
    (tmp_path / "data.json").write_text(json.dumps(table), encoding="utf-8")
    async with Client(build_server(settings.model_copy(update={"policies_dir": tmp_path}))) as client:
        answer = await client.call_tool("read_document", {"document": "shared/brief/deal-brief"})
    assert answer.is_error and "Unknown tool" in result_text(answer)


@pytest.mark.parametrize("roles", [[], ["default-roles-orrinmoor"], ["admin"]], ids=["none", "Keycloak's own", "invented"])
def test_a_good_token_without_a_role(settings, verifier, roles):  # noqa: F811
    with TestClient(create_app(settings, verifier), "https://localhost:8101") as web:
        answer = call_tool(web, "list_documents", token=token(settings, roles=roles)).json()["result"]
    assert answer["isError"] and "nobody has given you a role" in answer["content"][0]["text"]
