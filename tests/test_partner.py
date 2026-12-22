"""The valet key: what the partner accepts, and what the data room does without a caller."""
import pytest
from starlette.testclient import TestClient
from test_auth import OUR_KEY, token

from larkspur.mock.partner_api import create_partner_api
from larkspur.security.auth import KeycloakVerifier


@pytest.fixture
def partner(settings, monkeypatch):
    verifier = KeycloakVerifier(settings, audience=settings.partner_url)
    monkeypatch.setattr(verifier.keys, "get_signing_key_from_jwt", lambda token: OUR_KEY.public_key())
    return TestClient(create_partner_api(settings, verifier))


def ask(partner: TestClient, token: str):
    return partner.get("/filings/halvenwick", headers={"Authorization": f"Bearer {token}"})


def test_the_partner_wants_its_own_token(partner, settings):
    assert ask(partner, token(settings)).status_code == 401  # good for the data room, but not here
    valet_key = token(settings, aud=settings.partner_url, scope="partner:read")
    assert ask(partner, valet_key).json()["registered_name"] == "Halvenwick Devices GmbH"


@pytest.mark.anyio
async def test_without_a_caller_the_partner_is_not_asked(client):
    result = await client.call_tool("partner_filing", {"company": "halvenwick"})
    assert result.is_error and "who is asking" in result.content[0].text
