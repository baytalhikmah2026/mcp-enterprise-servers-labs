"""A stand-in for an outside partner: the company register "RegisterLink", with invented filings.

It isn't an MCP server, only a small web service that wants a token of its own.
Run:  uv run larkspur-partner-api
"""
import logging

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from larkspur.logs import setup_logging
from larkspur.security.auth import KeycloakVerifier
from larkspur.settings import Settings

log = logging.getLogger(__name__)
FILINGS = {
    "quillon": {"registered_name": "Quillon Biotherapeutics SE", "last_accounts": "2025", "open_charges": []},
    "halvenwick": {
        "registered_name": "Halvenwick Devices GmbH",
        "last_accounts": "2025",
        "open_charges": ["Machinery of one plant pledged to a bank as security for a loan (registered 2024)"],
    },
}


def create_partner_api(settings: Settings, verifier: KeycloakVerifier | None = None) -> Starlette:
    verifier = verifier or KeycloakVerifier(settings, audience=settings.partner_url)

    async def filing(request: Request) -> JSONResponse:
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        who = await verifier.verify_token(token) if scheme == "Bearer" else None
        if who is None or "partner:read" not in who.scopes:
            return JSONResponse({"error": "this token is not for RegisterLink"}, status_code=401)
        company = request.path_params["company"]
        if company not in FILINGS:
            return JSONResponse({"error": "no such company"}, status_code=404)
        user = who.claims.get("preferred_username", who.subject)
        log.info("filing of %s for %s, asked through %s", company, user, who.client_id)
        return JSONResponse({"company": company} | FILINGS[company])

    return Starlette(routes=[Route("/filings/{company}", filing)])


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    uvicorn.run(create_partner_api(settings), host=settings.http_host, port=8190, log_config=None, access_log=False)
