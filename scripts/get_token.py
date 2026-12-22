"""Fetch a token for the agent from Keycloak, the way the agent does it.

Run from the project folder:
  uv run python scripts/get_token.py dataroom:read           print the token, for use with curl
  uv run python scripts/get_token.py --show dataroom:read    print what's written in it
"""
import json
import sys

import httpx2
import jwt

from larkspur.settings import Settings

settings = Settings()
show = "--show" in sys.argv
scopes = [word for word in sys.argv[1:] if word != "--show"] or ["dataroom:read"]

answer = httpx2.post(
    f"{settings.issuer_url}/protocol/openid-connect/token",
    data={
        "grant_type": "client_credentials",
        "client_id": settings.agent_client_id,
        "client_secret": settings.agent_secret.get_secret_value(),
        "scope": " ".join(scopes),
    },
).json()
if "access_token" not in answer:
    raise SystemExit(f"Keycloak said no: {answer}")
token = answer["access_token"]
# Reading is not checking: anyone can read a token. Only the data room decides whether to believe it.
print(json.dumps(jwt.decode(token, options={"verify_signature": False}), indent=2) if show else token)
