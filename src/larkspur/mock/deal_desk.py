"""A stand-in for the screen in the deal team's room: it has a doorbell, and it only opens to people it knows.

Run:  uv run larkspur-deal-desk        (https://localhost:8191)
"""
import json
import time

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from larkspur.security.webhooks import MAX_AGE, NotGenuine, check, secrets_of
from larkspur.settings import Settings

MAX_BYTES = 10_000


def create_deal_desk(settings: Settings, show=print) -> Starlette:
    secrets = secrets_of(settings, "deal-desk")
    seen: dict[str, float] = {}  # the messages of the last few minutes

    async def doorbell(request: Request) -> Response:
        body = b""
        async for piece in request.stream():  # the raw text, as it came: a parsed one would have another seal
            body += piece
            if len(body) > MAX_BYTES:
                return Response(status_code=413)
        try:
            message_id = check(secrets, request.headers, body)
        except NotGenuine as error:
            show(f"turned away: {error}")
            return Response(status_code=401)  # to a stranger, we don't say why
        now = time.monotonic()
        for old in [key for key, at in seen.items() if now - at > 2 * MAX_AGE]:
            del seen[old]
        if message_id in seen:
            show("rang twice with the same message: heard it the first time")
            return Response(status_code=204)  # a yes, or they'd ring a third time
        seen[message_id] = now
        message = json.loads(body)
        show(f"ding dong: {message['type']}, {message['data']}")
        return Response(status_code=204)

    return Starlette(routes=[Route("/doorbell", doorbell, methods=["POST"])])


def main() -> None:
    settings = Settings()
    if not secrets_of(settings, "deal-desk"):
        raise SystemExit("LARKSPUR_DEAL_DESK_SECRET is missing in ~/.config/larkspur/larkspur.env")
    cert = settings.certs_dir / "deal-desk.crt"
    print("The deal desk is listening on https://localhost:8191/doorbell", flush=True)
    uvicorn.run(
        create_deal_desk(settings, show=lambda line: print(line, flush=True)), host="127.0.0.1", port=8191,
        ssl_certfile=cert, ssl_keyfile=cert.with_suffix(".key"), log_level="error",
    )
