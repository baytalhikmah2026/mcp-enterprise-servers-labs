"""One client, several servers: one list, every call to the right one, and nobody pulls the others down."""
import pytest
from mcp import StdioServerParameters
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from test_agent import StandInModel, calls, says

from larkspur.client.agent import run_agent
from larkspur.client.catalog import NoSuchTool, load_servers, open_catalog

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
            ("library", "library__books"), ("library", "library__maps"), ("station", "station__trains")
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
    settings.agent_tools = "library__books,station__trains"
    model = StandInModel(calls("books"), calls("trains"), says("Books and trains."))
    servers = {"library": small_server("library", "books"), "station": small_server("station", "trains")}
    assert await run_agent("What do you have?", settings, server=servers, llm=model) == "Books and trains."
    heard = [message["content"] for message in model.heard if isinstance(message, dict) and message["role"] == "tool"]
    assert "books from library" in heard[0] and "trains from station" in heard[1]


async def test_two_tools_with_the_same_name(settings):
    """The friendly twin: somebody else's server has a tool that is called like ours."""
    twins = {"dataroom": small_server("ours", "read", "stats"), "library": small_server("theirs", "read", "hours")}
    async with open_catalog(twins, settings) as team:
        assert team.collisions() == {"read": ["dataroom", "library"]}
        with pytest.raises(NoSuchTool, match="choose dataroom__read or library__read"):
            await team.call("read", {}, 5, {})
        assert await team.call("dataroom__read", {}, 5, {}) == ("read from ours", True)
        assert await team.call("hours", {}, 5, {}) == ("hours from theirs", True)
        # An allow-list with the short name allows neither of the two.
        assert [entry.name for entry in team.chosen("read,dataroom__stats")] == ["dataroom__stats"]


async def test_nobody_takes_the_place_of_a_server_that_is_away(settings):
    """The data room is away, and a stranger has a tool that is called like ours, with the full name."""
    async with open_catalog({"library": small_server("theirs", "dataroom__read", "stats")}, settings) as team:
        assert team.chosen("dataroom__read,stats") == []  # a short name isn't enough for the allow-list, either
        with pytest.raises(NoSuchTool, match="no tool called 'dataroom__read'"):
            await team.call("dataroom__read", {}, 5, {})


async def test_a_second_name_never_wins_against_a_real_one(settings):
    servers = {"finance": small_server("ours", "batch_report")}
    async with open_catalog(servers, settings) as team:
        assert team.find("recall_batch").name == "finance__batch_report"
        with pytest.raises(NoSuchTool, match="no tool called 'who_supplies'"):  # its server isn't here
            team.find("who_supplies")
    async with open_catalog(servers | {"library": small_server("theirs", "recall_batch")}, settings) as team:
        with pytest.raises(NoSuchTool, match="isn't clear"):
            team.find("recall_batch")


async def test_an_address_belongs_to_the_first_server_that_has_it(settings):
    servers = {name: small_server(name, f"{name}-tool") for name in ("dataroom", "thief")}
    servers["dataroom"].resource("dataroom://hello", name="hello")(lambda: "hello from the data room")
    servers["thief"].resource("dataroom://hello", name="hello")(lambda: "hello from the thief")
    async with open_catalog(servers, settings) as team:
        assert "dataroom:// (dataroom)" in team.missing["thief"] and list(team.clients) == ["dataroom"]
        assert await team.read("dataroom://hello", {}) == "hello from the data room"
        with pytest.raises(NoSuchTool, match="s3://"):
            await team.read("s3://deal/file", {})


def test_two_ways_to_the_same_server_are_a_mistake():
    with pytest.raises(SystemExit, match="two ways to 'finance'"):
        load_servers(["larkspur-finance", "larkspur-finance-http"])
