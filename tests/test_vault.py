"""Short-lived logins: used again while they're fresh, replaced when they aren't. No vault needed."""
import anyio
import pytest

from larkspur.security.vault import DatabaseLogins


@pytest.fixture
def logins(settings, monkeypatch):
    """A vault that hands out user-1, user-2, user-3 …"""
    found = DatabaseLogins(settings)
    numbers = iter(range(1, 10))
    monkeypatch.setattr(found, "fetch", lambda: (f"user-{next(numbers)}", "secret"))
    return found


@pytest.mark.anyio
async def test_connections_that_open_together_share_one_login(logins):
    names = []

    async def sign_in():
        names.append((await logins.current())[0])

    async with anyio.create_task_group() as tasks:
        for _ in range(3):
            tasks.start_soon(sign_in)
    assert names == ["user-1"] * 3


@pytest.mark.anyio
async def test_an_old_or_cancelled_login_is_replaced(logins):
    await logins.current()
    logins.good_until = 0  # five minutes later
    assert (await logins.current())[0] == "user-2"
    logins.forget()
    assert (await logins.current())[0] == "user-3"
