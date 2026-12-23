"""One client, several servers: one list, every call to the right one, and nobody pulls the others down."""
import pytest
from mcp import StdioServerParameters
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from test_agent import StandInModel, calls, says

from larkspur.client.agent import run_agent
from larkspur.client.catalog import load_servers, open_catalog

pytestmark = pytest.mark.anyio


def small_server(name: str, *tools: str) -> MCPServer:
    """A server whose tools only say who they are."""
    mcp = MCPServer(name)
    for tool in tools:
        mcp.add_tool(
            lambda tool=tool: f"{tool} from {name}", name=tool, description=f"says {tool}",
            annotations=ToolAnnotations(read_only_hint=True),
        )
    return mcp


async def test_one_list_and_every_call_goes_to_its_server(settings):
    servers = {"library": small_server("library", "books", "maps"), "station": small_server("station", "trains")}
    async with open_catalog(servers, settings) as team:
        assert [(entry.server, name) for name, entry in team.entries.items()] == [
            ("library", "books"), ("library", "maps"), ("station", "trains")
        ]
        assert await team.call("trains", {}, 5, {}) == ("trains from station", True)
        assert await team.call("books", {}, 5, {}) == ("books from library", True)


async def test_a_server_that_is_away_or_asleep_is_reported_and_the_others_work(settings):
    settings.catalog_seconds = 1
    servers = {
        "away": StdioServerParameters(command="there-is-no-such-program"),
        "asleep": StdioServerParameters(command="sleep", args=["60"]),
        "station": small_server("station", "trains"),
    }
    async with open_catalog(servers, settings) as team:
        assert list(team.clients) == ["station"]
        assert team.missing["asleep"] == "no answer within 1 seconds"
        assert team.missing["away"].startswith("FileNotFoundError")
        assert await team.call("trains", {}, 5, {}) == ("trains from station", True)


async def test_the_agent_works_with_two_servers_in_one_conversation(settings):
    settings.agent_tools = "books,trains"
    model = StandInModel(calls("books"), calls("trains"), says("Books and trains."))
    servers = {"library": small_server("library", "books"), "station": small_server("station", "trains")}
    assert await run_agent("What do you have?", settings, server=servers, llm=model) == "Books and trains."
    heard = [message["content"] for message in model.heard if isinstance(message, dict) and message["role"] == "tool"]
    assert "books from library" in heard[0] and "trains from station" in heard[1]


def test_two_ways_to_the_same_server_are_a_mistake():
    with pytest.raises(SystemExit, match="two ways to 'finance'"):
        load_servers(["larkspur-finance", "larkspur-finance-http"])
