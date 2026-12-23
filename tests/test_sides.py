"""Who sees which rows. The side comes from the token, and the database keeps to it."""
import pytest
from mcp import Client
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver.exceptions import ToolError
from test_finance import PaperStore

from larkspur.client.agent import load_server
from larkspur.security import auth
from larkspur.servers.finance import build_server
from larkspur.settings import Settings
from larkspur.stores.finance import FinanceStore


def signed_in(monkeypatch, claims: dict, subject: str = "someone", scopes: tuple[str, ...] = ()) -> None:
    """From now on, every call comes from someone whose token says this."""
    token = AccessToken(token="t", client_id="desk", scopes=list(scopes), subject=subject, claims=claims)
    monkeypatch.setattr(auth, "get_access_token", lambda: token)


def test_the_token_beats_the_setting(settings, monkeypatch):
    settings.side = "advisor"
    signed_in(monkeypatch, {"side": "quillon"})
    assert auth.caller_side(settings) == "quillon"


@pytest.mark.parametrize("claims", [{}, {"side": ""}, {"side": "everybody"}])
def test_no_side_or_an_unknown_one_sees_nothing(settings, monkeypatch, claims):
    settings.side = "advisor"  # must not help
    signed_in(monkeypatch, claims)
    with pytest.raises(ToolError):
        auth.caller_side(settings)


@pytest.mark.anyio
async def test_a_side_can_t_be_passed_as_an_argument(settings):
    settings.side = "quillon"
    store = PaperStore()
    async with Client(build_server(settings, store=store)) as client:
        answer = await client.call_tool("batch_report", {"batch": "HV-0398", "side": "advisor"})
    assert answer.is_error
    assert store.asked_for == "quillon"


def test_a_started_server_gets_our_settings_and_nothing_else(monkeypatch):
    monkeypatch.setenv("LARKSPUR_SIDE", "quillon")
    monkeypatch.setenv("SOMETHING_ELSE", "private")
    env = load_server("larkspur-finance").env
    assert env["LARKSPUR_SIDE"] == "quillon"
    assert "SOMETHING_ELSE" not in env


@pytest.mark.services
@pytest.mark.anyio
async def test_the_real_database_keeps_the_sides_apart():
    async with FinanceStore(Settings()) as store:
        assert len(await store.customer("halvenwick", "Bellmere")) == 2
        assert await store.customer("quillon", "Bellmere") == []
        assert await store.batch("quillon", "HV-0417") is None
        assert await store.customer("", "Bellmere") == []  # nothing left over from the callers before
        assert len(await store.figures("quillon", "quillon", "cash")) == 4
        assert await store.figures("quillon", "halvenwick", "cash") == []
