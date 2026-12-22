"""The server's log: one JSON object per line on standard error, so people and programs can both read it."""
import json
import logging
from datetime import UTC, datetime


class JsonLines(logging.Formatter):
    """Turns a log record into one line of JSON. Extra facts travel in `extra={"fields": {...}}`."""

    def format(self, record: logging.LogRecord) -> str:
        line = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        line |= getattr(record, "fields", {})
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False)


def setup_logging(level: str) -> None:
    """Send every log line of this program to standard error as JSON. Call it once, before anything logs."""
    handler = logging.StreamHandler()  # standard error by default: standard output belongs to MCP
    handler.setFormatter(JsonLines())
    logging.basicConfig(level=level.upper(), handlers=[handler], force=True)
