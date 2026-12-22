"""The valet key: swap a caller's token for a narrower one that opens a single door at a partner's."""
import httpx2

from larkspur.settings import Settings

TOKEN_EXCHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"
ACCESS_TOKEN = "urn:ietf:params:oauth:token-type:access_token"


async def swap_token(settings: Settings, token: str, scope: str) -> str:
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
    return answer.json()["access_token"]
