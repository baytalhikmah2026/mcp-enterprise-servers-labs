"""Tokens: which ones the data room believes, and what each caller may do with theirs."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from starlette.testclient import TestClient
from test_http import call_tool

from larkspur.security.auth import KeycloakVerifier
from larkspur.servers.http import create_app

OUR_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
RIVAL_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def verifier(settings, monkeypatch) -> KeycloakVerifier:
    """The real checks, with a key made here instead of Keycloak's."""
    verifier = KeycloakVerifier(settings)
    monkeypatch.setattr(verifier.keys, "get_signing_key_from_jwt", lambda token: OUR_KEY.public_key())
    return verifier


@pytest.fixture
def web(settings, verifier):
    with TestClient(create_app(settings, verifier), "https://localhost:8101") as web:
        yield web


def token(settings, key=OUR_KEY, algorithm="RS256", **changes) -> str:
    """A good token, unless `changes` says otherwise."""
    now = int(time.time())
    claims = {
        "iss": settings.issuer_url,
        "aud": settings.public_url,
        "sub": "analyst-1",
        "azp": "larkspur-agent",
        "preferred_username": "ada",
        "roles": ["clean-team"],
        "scope": "dataroom:read",
        "iat": now,
        "exp": now + 300,
    }
    return jwt.encode(claims | changes, key, algorithm=algorithm)


def test_a_good_token_says_who_is_calling(settings, verifier):
    who = verifier.check(token(settings))
    assert (who.client_id, who.subject, who.scopes) == ("larkspur-agent", "analyst-1", ["dataroom:read"])


@pytest.mark.parametrize(
    "changes",
    [
        {"aud": "https://intranet.orrinmoor.test"},
        {"iss": "http://rival.example/realms/orrinmoor"},
        {"exp": int(time.time()) - 60},
        {"key": RIVAL_KEY},
        {"key": None, "algorithm": "none"},
    ],
    ids=["for another server", "from another issuer", "expired", "signed by a rival", "not signed at all"],
)
def test_tokens_we_do_not_believe(settings, verifier, changes):
    assert verifier.check(token(settings, **changes)) is None


def test_no_token_and_too_small_a_token(web, settings):
    assert call_tool(web, "list_documents").status_code == 401
    no_read = token(settings, scope="dataroom:write")
    assert call_tool(web, "list_documents", token=no_read).status_code == 403


def test_writing_needs_its_own_scope(web, settings):
    note = {"name": "first-look", "text": "Cash is fine."}
    refused = call_tool(web, "write_note", note, token=token(settings)).json()["result"]
    assert refused["isError"] and "dataroom:write" in refused["content"][0]["text"]
    allowed = call_tool(web, "write_note", note, token=token(settings, scope="dataroom:read dataroom:write"))
    assert not allowed.json()["result"]["isError"]


def test_a_job_belongs_to_whoever_started_it(web, settings):
    mine, theirs = token(settings), token(settings, sub="analyst-2")
    job = call_tool(web, "start_indexing", token=mine).json()["result"]["structuredContent"]
    ticket = {"job_id": job["job_id"]}
    assert not call_tool(web, "job_status", ticket, token=mine).json()["result"]["isError"]
    assert call_tool(web, "job_status", ticket, token=theirs).json()["result"]["isError"]
