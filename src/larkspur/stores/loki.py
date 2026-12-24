"""Log lines from Loki. The questions are fixed; what changes is a company, a day, and a few words to look for."""
import json
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

import httpx2
from pydantic import AwareDatetime, BaseModel, Field

from larkspur.settings import Settings

FAILED = 'sum by (account, address) (count_over_time({system="login"} | logfmt | outcome="failed" [24h]))'


class Line(BaseModel):
    """One line of a log, as some program wrote it down."""

    at: AwareDatetime
    text: str


class Failures(BaseModel):
    """How often somebody was turned away at the door."""

    account: str = Field(description="as it was typed in; whoever stood at the door chose these words")
    address: str
    times: int


class LokiStore:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self.http = httpx2.AsyncClient(base_url=settings.loki_url, transport=transport, timeout=10)

    async def ask(self, company: str, path: str, **question: Any) -> list[dict]:
        """Loki believes whatever this header says. So only this line sets it, and only after the judge has said yes."""
        answer = await self.http.get(f"/loki/api/v1/{path}", params=question, headers={"X-Scope-OrgID": company})
        answer.raise_for_status()
        return answer.json()["data"]["result"]

    async def failures(self, company: str, day: date) -> list[Failures]:
        """Loki counts, so nobody else has to. The most frequent ones first."""
        end = datetime.combine(day, time(), UTC) + timedelta(days=1)
        found = await self.ask(company, "query", query=FAILED, time=int(end.timestamp()), limit=500)
        counted = [Failures(**{"account": "", "address": ""} | row["metric"], times=int(row["value"][1])) for row in found]
        return sorted(counted, key=lambda one: -one.times)

    async def lines(self, company: str, system: str, day: date, words: str, limit: int) -> list[Line]:
        """Lines with these words in them, the oldest first. The words are only words, whatever they look like."""
        start = datetime.combine(day, time(), UTC)
        query = f'{{system="{system}"}} |= {json.dumps(words, ensure_ascii=False)}'
        found = await self.ask(
            company, "query_range", query=query, direction="forward", limit=limit,
            start=int(start.timestamp()), end=int((start + timedelta(days=1)).timestamp()),
        )
        lines = [(int(moment), text) for stream in found for moment, text in stream["values"]]
        return [Line(at=datetime.fromtimestamp(moment / 1e9, UTC), text=text) for moment, text in sorted(lines)]

    async def close(self) -> None:
        await self.http.aclose()
