"""Sign in as a person: in the browser, at Keycloak. We never see the password."""
import ssl
from pathlib import Path

import httpx2
from mcp.client.oauth import BrowserAuth, FileOAuthStore, RegisteredClient, ServerSettings

from larkspur.network import scopes_for
from larkspur.settings import Settings

STORE = Path.home() / ".config" / "larkspur" / "sign-in"  # outside the project, like every secret


def browser_auth(address: str, settings: Settings, tls: ssl.SSLContext) -> BrowserAuth:
    """Opens the browser when nobody is signed in yet, and remembers the sign-in, encrypted, for next time."""
    desk = RegisteredClient(issuer=settings.issuer_url, client_id="larkspur-desk")
    return BrowserAuth(
        "Larkspur desk",
        store=FileOAuthStore(STORE, encryption_key=settings.login_key.get_secret_value()),
        server_settings={address: ServerSettings(client=desk, scopes=scopes_for(settings, address))},
        http_client_factory=lambda: httpx2.AsyncClient(verify=tls),
    )
