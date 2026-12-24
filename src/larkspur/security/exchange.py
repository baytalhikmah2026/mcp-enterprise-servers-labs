"""The valet key: swap a caller's token for a narrower one that opens a single door at a partner's."""
import time

import httpx2
from mcp.server.auth.provider import AccessToken

from larkspur.settings import Settings

TOKEN_EXCHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"
ACCESS_TOKEN = "urn:ietf:params:oauth:token-type:access_token"
TOO_CLOSE = 30  # seconds: a key that ends this soon isn't used any more


async def swap(settings: Settings, token: str, scope: str) -> dict:
    """Ask Keycloak for a token about the same person, but only for `scope`. The old one never leaves this server."""
    async with httpx2.AsyncClient(timeout=5) as http:
        answer = await http.post(
            f"{settings.keycloak_address or settings.issuer_url}/protocol/openid-connect/token",
            auth=(settings.server_client_id, settings.server_secret.get_secret_value()),
            data={
                "grant_type": TOKEN_EXCHANGE,
                "subject_token": token,
                "subject_token_type": ACCESS_TOKEN,
                "scope": scope,
            },
        )
        answer.raise_for_status()
    return answer.json()


async def swap_token(settings: Settings, token: str, scope: str) -> str:
    """The new token alone."""
    return (await swap(settings, token, scope))["access_token"]


class KeyRing:
    """Swapped tokens that are still good, only in this program's memory. One hook for each caller's token and scope."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.hooks: dict[tuple[str, str], tuple[str, float]] = {}

    async def swap(self, who: AccessToken, scope: str) -> str:
        hook, now = (who.token, scope), time.time()  # their whole token: another person, or another sign-in, is another hook
        if hook in self.hooks and self.hooks[hook][1] > now:
            return self.hooks[hook][0]
        fresh = await swap(self.settings, who.token, scope)
        ends = min(now + fresh["expires_in"], who.expires_at or now) - TOO_CLOSE  # never longer than their own token
        self.hooks = {one: key for one, key in self.hooks.items() if key[1] > now}  # throw the old ones away
        self.hooks[hook] = fresh["access_token"], ends
        return fresh["access_token"]
