"""Tokens: who is calling, and what they may do. Keycloak writes them, and we only check them."""
import logging

import anyio
import jwt
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError

from larkspur.settings import Settings

log = logging.getLogger(__name__)
SIDES = ("quillon", "halvenwick", "advisor")


class KeycloakVerifier(TokenVerifier):
    """Accepts a token only if Keycloak signed it, for this server, and it hasn't expired."""

    def __init__(self, settings: Settings, audience: str | None = None) -> None:
        self.issuer = settings.issuer_url
        self.audience = audience or settings.public_url
        # Keycloak publishes the public half of its signing keys here. We remember them for 5 minutes.
        self.keys = jwt.PyJWKClient(f"{settings.keycloak_address or self.issuer}/protocol/openid-connect/certs", lifespan=300, timeout=5)

    async def verify_token(self, token: str) -> AccessToken | None:
        # Fetching keys can block for a moment, so it happens in a thread and other callers aren't held up.
        return await anyio.to_thread.run_sync(self.check, token)

    def check(self, token: str) -> AccessToken | None:
        """The facts in the token, or None if we don't believe it."""
        try:
            claims = jwt.decode(
                token,
                self.keys.get_signing_key_from_jwt(token),
                algorithms=["RS256"],  # ours to choose, never the token's
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError as error:
            log.warning("token refused: %s", error)
            return None
        return AccessToken(
            token=token,
            client_id=claims.get("azp", ""),
            scopes=claims.get("scope", "").split(),
            expires_at=claims["exp"],
            resource=self.audience,
            subject=claims["sub"],
            claims=claims,
        )


def token_rules(settings: Settings, *scopes: str) -> AuthSettings:
    """What the server tells its callers: where to get a token, and the least it must allow."""
    scopes = scopes or ("dataroom:read", "dataroom:write")
    return AuthSettings(
        issuer_url=settings.issuer_url,
        resource_server_url=settings.public_url,
        required_scopes=[scopes[0]],
        scopes_supported=list(scopes),
        validate_token_resource=True,
    )


def caller() -> AccessToken | None:
    """The checked token of whoever is calling, or None on stdio, where the caller is you."""
    return get_access_token()


def caller_id() -> str:
    """Tells one caller from another; empty on stdio."""
    who = caller()
    return who.subject if who else ""


def caller_side(settings: Settings) -> str:
    """Whose rows the caller may see. It comes from the checked token, never from an argument."""
    who = caller()
    side = (who.claims or {}).get("side", "") if who else settings.side  # on stdio, the caller is you
    if side not in SIDES:
        raise ToolError("nobody has said which side you belong to, so there is nothing to show")
    return side


def need_scope(scope: str) -> None:
    """Refuse the tool call if the caller's token doesn't allow it."""
    who = caller()
    if who and scope not in who.scopes:
        raise ToolError(f"your token doesn't allow this; it needs the scope {scope}")
