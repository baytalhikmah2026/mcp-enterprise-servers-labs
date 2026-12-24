"""What has happened in the hall, in one small file. It's still there after a power cut."""
import sqlite3
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, Field

TABLES = """
CREATE TABLE IF NOT EXISTS readings (at REAL PRIMARY KEY, tenths INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS summaries (number INTEGER PRIMARY KEY AUTOINCREMENT, summary TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0);
"""
KEEP = 24 * 3600  # single readings stay for one day; the summaries stay for good


class Summary(BaseModel):
    """Many readings in one line."""

    number: int = Field(default=0, description="counts up by one, without a gap")
    hall: str = "hall-2"
    since: datetime
    readings: int = Field(description="how many readings are behind this line")
    lowest: Decimal = Field(description="degrees Celsius")
    average: Decimal
    highest: Decimal


class Diary:
    def __init__(self, file: Path) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(file, isolation_level=None, timeout=5)
        self.db.executescript(TABLES)

    def note(self, at: float, degrees: Decimal) -> None:
        self.db.execute("INSERT OR REPLACE INTO readings VALUES (?, ?)", (at, int(degrees * 10)))

    def sum_up(self, start: float, end: float) -> Summary | None:
        """One line about everything between two moments. Nothing was read? Then there's nothing to say."""
        found = self.db.execute(
            "SELECT count(*), min(tenths), avg(tenths), max(tenths) FROM readings WHERE at >= ? AND at < ?", (start, end)
        ).fetchone()
        self.db.execute("DELETE FROM readings WHERE at < ?", (end - KEEP,))
        if not found[0]:
            return None
        lowest, average, highest = (Decimal(round(tenths)) / 10 for tenths in found[1:])
        summary = Summary(
            since=datetime.fromtimestamp(start, UTC), readings=found[0], lowest=lowest, average=average, highest=highest
        )
        added = self.db.execute("INSERT INTO summaries (summary) VALUES (?)", (summary.model_dump_json(exclude={"number"}),))
        return summary.model_copy(update={"number": added.lastrowid})

    def waiting(self) -> list[Summary]:
        """What the office hasn't confirmed yet, the oldest first."""
        return self.select("SELECT number, summary FROM summaries WHERE sent = 0 ORDER BY number LIMIT 500")

    def last(self, count: int) -> list[Summary]:
        return self.select("SELECT number, summary FROM summaries ORDER BY number DESC LIMIT ?", count)

    def select(self, question: str, *values: int) -> list[Summary]:
        rows = self.db.execute(question, values)
        return [Summary.model_validate_json(text).model_copy(update={"number": number}) for number, text in rows]

    def confirmed(self, number: int) -> None:
        self.db.execute("UPDATE summaries SET sent = 1 WHERE number = ?", (number,))
