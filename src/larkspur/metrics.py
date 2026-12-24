"""The numbers we count about tool calls. Lab 21 lets Prometheus collect them."""
from prometheus_client import Counter, Gauge, Histogram

# Made once per program, never inside build_server(): the same name can't be registered twice.
TOOL_CALLS = Counter("larkspur_tool_calls", "Tool calls, by tool and by how they ended", ["tool", "outcome"])
CACHE_REQUESTS = Counter("larkspur_cache_requests", "Looks at the shelf, by server and result", ["server", "result"])
TOOL_LATENCY = Histogram("larkspur_tool_latency_seconds", "How long tool calls took", ["tool"])
ANSWER_BYTES = Histogram(
    "larkspur_answer_bytes", "How much text our tools hand to a model", ["tool"],
    buckets=[500, 1_000, 2_000, 5_000, 10_000, 20_000, 50_000, 100_000],
)
POOL_IN_USE = Gauge("larkspur_pool_in_use", "Open lines that somebody is using right now", ["pool"])
POOL_WAITING = Gauge("larkspur_pool_waiting", "Callers who wait for a free line", ["pool"])
FROM_COPY = Counter("larkspur_answers_from_copy", "Answers that came from the copy, because the database was down")
