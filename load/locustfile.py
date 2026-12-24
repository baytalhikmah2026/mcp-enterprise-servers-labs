"""A crowd of agents at our own front door. Each one asks for the list of documents, thinks for a moment, and asks again.

Run from the project folder:  scripts/stress.sh
Never point this at a computer that isn't yours.
"""
import json
import os
import ssl
from collections import defaultdict

from locust import FastHttpUser, LoadTestShape, between, events, task

from larkspur.perf.stopwatch import percentile

CERTS = "infra/certs/out"
VERSION = "2026-07-28"
STEPS = [int(number) for number in os.environ.get("LOAD_STEPS", "1,10,25,50,100").split(",")]  # agents at the same time
SECONDS = int(os.environ.get("LOAD_SECONDS", "20"))  # for each step
SETTLE = 3  # seconds at the start of a step that don't count
QUESTION = {
    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
    "params": {"name": "list_documents", "arguments": {}, "_meta": {
        "io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "crowd", "version": "1"},
        "io.modelcontextprotocol/clientCapabilities": {},
    }},
}
HEADERS = {
    "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": VERSION,
    "Mcp-Method": "tools/call", "Mcp-Name": "list_documents", "Authorization": f"Bearer {os.environ['LOAD_TOKEN']}",
}
seen: dict[int, list[tuple[float, str]]] = defaultdict(list)  # step -> how long each call took, and how it ended


def our_line() -> ssl.SSLContext:
    """Locust would accept any certificate if we let it. We don't."""
    context = ssl.create_default_context(cafile=f"{CERTS}/ca.crt")
    context.load_cert_chain(f"{CERTS}/agent.crt", f"{CERTS}/agent.key")
    return context


class Agent(FastHttpUser):
    host = "https://localhost:8101"
    wait_time = between(1, 3)  # an agent thinks for two seconds, more or less
    insecure = False
    ssl_context_factory = staticmethod(our_line)

    @task
    def ask(self) -> None:
        with self.client.post("/mcp", json=QUESTION, headers=HEADERS, catch_response=True) as answer:
            ending = str(answer.status_code)
            if answer.status_code == 200:
                text = answer.text
                found = json.loads(text[text.index("{"):])  # a stream starts with "event: message"
                ending = "turned away" if found.get("result", {}).get("isError") else "ok"
            answer.success() if ending == "ok" else answer.failure(ending)
            step, into = divmod(self.environment.shape_class.get_run_time(), SECONDS)
            if into > SETTLE:
                seen[int(step)].append((answer.request_meta["response_time"], ending))


class Steps(LoadTestShape):
    """More agents every few seconds."""

    def tick(self) -> tuple[int, float] | None:
        step = int(self.get_run_time() // SECONDS)
        return (STEPS[step], 100) if step < len(STEPS) else None


@events.quitting.add_listener
def show(environment, **_) -> None:
    print(f"\n{'agents':>7}{'calls/s':>9}{'median':>9}{'P95':>9}{'not ok':>9}")
    for step, calls in sorted(seen.items()):
        times = [took for took, _ in calls]
        bad = [ending for _, ending in calls if ending != "ok"]
        print(f"{STEPS[step]:>7}{len(calls) / (SECONDS - SETTLE):>9.1f}{percentile(times, 50):>6.0f} ms{percentile(times, 95):>6.0f} ms"
              f"{len(bad) / len(calls):>9.0%}  {', '.join(sorted(set(bad)))}")
