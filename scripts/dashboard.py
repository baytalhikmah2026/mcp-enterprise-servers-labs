"""The cockpit's eight instruments, as code. Writes infra/grafana/larkspur.json, which Grafana reads.

Run from the project folder:  uv run python scripts/dashboard.py
"""
import json
from pathlib import Path

OUT = Path("infra/grafana/larkspur.json")
CALLS = 'larkspur_tool_calls_total{app="dataroom"}'
PANELS = [  # what we want to know, the unit, the question to Prometheus, and the name of each line
    ("How busy are we?", "reqps", f"sum by (tool) (rate({CALLS}[1m]))", "{{tool}}"),
    ("How much do the models read?", "Bps", 'sum by (tool) (rate(larkspur_answer_bytes_sum{app="dataroom"}[1m]))', "{{tool}}"),
    ("How do the calls end?", "reqps", f"sum by (outcome) (rate({CALLS}[1m]))", "{{outcome}}"),
    ("How long do people wait? (95 of 100 calls are faster)", "s",
     'histogram_quantile(0.95, sum by (le, tool) (rate(larkspur_tool_latency_seconds_bucket{app="dataroom"}[1m])))', "{{tool}}"),
    ("Which house has the visitors?", "reqps", f"sum by (color) (rate({CALLS}[1m]))", "{{color}}"),
    ("How many copies are there?", "short", 'count by (color) (up{app="dataroom"} == 1)', "{{color}}"),
    ("How big are the answers? (95 of 100 are smaller)", "bytes",
     'histogram_quantile(0.95, sum by (le, tool) (rate(larkspur_answer_bytes_bucket{app="dataroom"}[1m])))', "{{tool}}"),
    ("How much memory does each copy need?", "bytes", 'process_resident_memory_bytes{app="dataroom"}', "{{pod}}"),
]
COLORS = {"blue": "blue", "green": "green", "jobs": "purple", "ok": "green", "refused": "orange", "turned_away": "red"}


def panel(number: int, title: str, unit: str, question: str, name: str) -> dict:
    """One instrument. Two of them stand side by side."""
    return {
        "id": number + 1,
        "title": title,
        "type": "timeseries",
        "datasource": {"type": "prometheus", "uid": "prometheus"},
        "gridPos": {"x": number % 2 * 12, "y": number // 2 * 8, "w": 12, "h": 8},
        "targets": [{"refId": "A", "expr": question, "legendFormat": name}],
        "fieldConfig": {
            "defaults": {"unit": unit, "min": 0, "custom": {"fillOpacity": 15, "lineWidth": 2}},
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": line},
                    "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": color}}],
                }
                for line, color in COLORS.items()
            ],
        },
    }


def dashboard() -> dict:
    return {
        "uid": "larkspur",
        "title": "Project Larkspur: the data room",
        "schemaVersion": 41,
        "refresh": "10s",
        "time": {"from": "now-15m", "to": "now"},
        "panels": [panel(number, *what) for number, what in enumerate(PANELS)],
    }


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dashboard(), indent=2) + "\n", encoding="utf-8")
    print(f"{OUT}: {len(PANELS)} instruments")
