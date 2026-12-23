"""What does the numbers desk get in exchange for the lead's token? And what doesn't it get?

Run from the project folder:  uv run python scripts/show_swap.py
"""
import anyio
import httpx2
import jwt

from larkspur.network import for_server
from larkspur.security.exchange import swap_token
from larkspur.settings import Settings


def show(title: str, token: str) -> None:
    claims = jwt.decode(token, options={"verify_signature": False})  # only to look at it, never to believe it
    print(title)
    for name in ("preferred_username", "azp", "aud", "scope"):
        print(f"  {name:20}{claims.get(name)}")


async def main() -> None:
    settings = Settings()
    async with httpx2.AsyncClient() as http:
        answer = await http.post(
            f"{settings.issuer_url}/protocol/openid-connect/token",
            auth=(settings.agent_client_id, settings.agent_secret.get_secret_value()),
            data={"grant_type": "client_credentials", "scope": "numbers-desk:read"},
        )
    token = answer.raise_for_status().json()["access_token"]
    desk = for_server(settings, "numbers-desk")
    show("What the lead brings along:", token)
    show("What the desk takes to the finance server:", await swap_token(desk, token, "finance:read"))
    for scope in ("dataroom:read", "memory:write"):
        try:
            await swap_token(desk, token, scope)
            print(f"{scope}: allowed")
        except httpx2.HTTPStatusError as error:
            print(f"{scope}: refused, {error.response.json()['error_description']}")


anyio.run(main)
