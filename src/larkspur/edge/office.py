"""The other end of the line: the office takes summaries, each one exactly once.

Run by infra/edge/compose.yaml:  python -m larkspur.edge.office
"""
import logging
import sqlite3
from pathlib import Path

import uvicorn
from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from larkspur.edge.diary import Summary
from larkspur.logs import setup_logging
from larkspur.security.tls import server_context
from larkspur.settings import Settings

log = logging.getLogger(__name__)
TABLE = "CREATE TABLE IF NOT EXISTS summaries (hall TEXT, number INTEGER, summary TEXT, PRIMARY KEY (hall, number))"


def create_office(file: Path | str) -> Starlette:
    db = sqlite3.connect(file, isolation_level=None)
    db.execute(TABLE)

    async def take(request: Request) -> JSONResponse:
        try:
            summary = Summary.model_validate_json(await request.body())
        except ValidationError:
            return JSONResponse({"error": "that isn't a summary"}, status_code=422)
        row = summary.hall, summary.number, summary.model_dump_json()
        new = db.execute("INSERT OR IGNORE INTO summaries VALUES (?, ?, ?)", row).rowcount == 1
        if new:
            log.info("%s number %d: %s degrees, from %d readings", *row[:2], summary.average, summary.readings)
        else:
            log.warning("%s number %d again: we have it already", *row[:2])
        return JSONResponse({"number": summary.number, "new": new})  # both answers mean: you can cross it off

    return Starlette(routes=[Route("/summaries", take, methods=["POST"])])


def main() -> None:
    settings = Settings()
    setup_logging(settings.log_level)
    tls = server_context(settings)
    uvicorn.run(create_office(settings.edge_diary), host=settings.http_host, port=9443,
                ssl_context_factory=lambda config, default: tls, log_config=None, access_log=False)


if __name__ == "__main__":
    main()
