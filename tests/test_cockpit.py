"""The cockpit asks only for numbers that we really count."""
import json
import re
from pathlib import Path

from prometheus_client import REGISTRY

from larkspur import metrics  # noqa: F401  (makes our counters known)

OURS = {name for metric in REGISTRY.collect() if metric.name.startswith("larkspur_") for name in
        (f"{metric.name}_{end}" if end else metric.name for end in ("", "total", "sum", "count", "bucket"))}


def names_in(text):
    return set(re.findall(r"\blarkspur_\w+", text))


def test_every_instrument_and_alarm_uses_a_number_that_exists():
    board = json.loads(Path("infra/grafana/larkspur.json").read_text(encoding="utf-8"))
    asked = names_in(" ".join(panel["targets"][0]["expr"] for panel in board["panels"]))
    alarms = names_in(Path("infra/prometheus/alerts.yaml").read_text(encoding="utf-8"))
    assert len(board["panels"]) == 8 and asked and alarms
    assert asked | alarms <= OURS


def test_nobody_learns_a_name_from_the_numbers():
    counters = [metrics.TOOL_CALLS, metrics.TOOL_LATENCY, metrics.ANSWER_BYTES, metrics.CACHE_REQUESTS]
    labels = {label for counter in counters for label in counter._labelnames}
    assert not labels & {"user", "subject", "client_id", "document"}
