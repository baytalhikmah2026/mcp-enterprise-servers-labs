"""The governance page: what the assistant did, who said no, and who can stop it. For people who don't read logs.

It only reads. Nothing on this page changes anything, and it is only there for this computer.
Run:  uv run larkspur-governance      and open http://127.0.0.1:8110
"""
import uvicorn
from jinja2 import Environment, PackageLoader, StrictUndefined
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.routing import Route

from larkspur.compliance import look_at_the_books, paused, register
from larkspur.settings import Settings

PORT = 8110
# autoescape: whatever stands in the logbook is shown as text. It never becomes a part of the page.
pages = Environment(loader=PackageLoader("larkspur"), autoescape=True, undefined=StrictUndefined)
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
    "Cache-Control": "no-store",
    "Refresh": "30",  # a fresh look every half minute
}


def create_page(settings: Settings | None = None) -> Starlette:
    settings = settings or Settings()

    def page(request: Request) -> HTMLResponse:  # not async: Starlette runs it in a thread, because it reads files
        facts, laws = look_at_the_books(settings), register(settings.compliance_dir)
        html = pages.get_template("governance.html").render(facts=facts, laws=laws, paused=paused(settings))
        return HTMLResponse(html, headers=HEADERS)

    hosts = Middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return Starlette(routes=[Route("/", page)], middleware=[hosts])


def main() -> None:
    uvicorn.run(create_page(), host="127.0.0.1", port=PORT, log_level="warning")
