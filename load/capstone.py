"""A crowd at three doors at the same time: finance, the research library and the stock market.

Run from the project folder:  scripts/crucible.sh
Never point this at a computer that isn't yours.
"""
import json
import os
import ssl
from collections import defaultdict

from locust import FastHttpUser, LoadTestShape, between, events, task

from larkspur.network import PORTS
from larkspur.perf.stopwatch import percentile
from larkspur.security.context import PURPOSE

CERTS = "infra/certs/out"
VERSION = "2026-07-28"
STEPS = [int(number) for number in os.environ.get("LOAD_STEPS", "3,10,20,40").split(",")]  # agents at the same time
SECONDS = int(os.environ.get("LOAD_SECONDS", "20"))  # for each step
SETTLE = 3  # seconds at the start of a step that don't count
TOKENS = json.loads(os.environ["LOAD_TOKENS"])  # one per server: a token for one door doesn't open another
seen: dict[tuple[int, str], list[tuple[float, str]]] = defaultdict(list)  # step and server -> how long, and how it ended


def our_line() -> ssl.SSLContext:
    """Locust would accept any certificate if we let it. We don't."""
    context = ssl.create_default_context(cafile=f"{CERTS}/ca.crt")
    context.load_cert_chain(f"{CERTS}/agent.crt", f"{CERTS}/agent.key")
    return context


class Analyst(FastHttpUser):
    """What all three have in common. `weight` below says how many of them there are."""

    abstract = True
    insecure = False
    ssl_context_factory = staticmethod(our_line)
    wait_time = between(1, 3)
    server, tool, arguments = "", "", {}

    def on_start(self) -> None:
        self.headers = {
            "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": VERSION, "Mcp-Method": "tools/call",
            "Mcp-Name": self.tool, "Authorization": f"Bearer {TOKENS[self.server]}",
        }
        self.question = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": self.tool, "arguments": self.arguments, "_meta": {
                "io.modelcontextprotocol/protocolVersion": VERSION, PURPOSE: "valuation",
                "io.modelcontextprotocol/clientInfo": {"name": "crowd", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {},
            }}}

    @task
    def ask(self) -> None:
        address = f"https://localhost:{PORTS[self.server]}/mcp"
        with self.client.post(address, json=self.question, headers=self.headers, catch_response=True) as answer:
            ending = str(answer.status_code)
            if answer.status_code == 200:
                found = json.loads(answer.text[answer.text.index("{"):])
                ending = "turned away" if found.get("result", {}).get("isError") else "ok"
            answer.success() if ending == "ok" else answer.failure(ending)
            step, into = divmod(self.environment.shape_class.get_run_time(), SECONDS)
            if into > SETTLE:
                seen[int(step), self.server].append((answer.request_meta["response_time"], ending))


class Accountant(Analyst):
    host, weight = "https://localhost:8102", 5
    server, tool, arguments = "finance", "quarterly_figures", {"company": "quillon", "item": "revenue"}


class Researcher(Analyst):
    host, weight = "https://localhost:8103", 3
    server, tool, arguments = "ip-library", "search_by_meaning", {"question": "How often does a patient need the drug QB-22?"}


class Trader(Analyst):
    host, weight = "https://localhost:8113", 2
    server, tool, arguments = "market-wire", "peer_multiples", {}


class Steps(LoadTestShape):
    """More agents every few seconds."""

    def tick(self) -> tuple[int, float] | None:
        step = int(self.get_run_time() // SECONDS)
        return (STEPS[step], 100) if step < len(STEPS) else None


@events.quitting.add_listener
def show(environment, **_) -> None:
    """One line per step and server. The last column compares with the quiet first step."""
    print(f"\n{'agents':>7}  {'server':<12}{'calls/s':>8}{'median':>10}{'P95':>10}{'not ok':>8}{'slower':>9}")
    rest: dict[str, float] = {}
    for (step, server), calls in sorted(seen.items()):
        times = [took for took, _ in calls]
        median, bad = percentile(times, 50), [ending for _, ending in calls if ending != "ok"]
        rest.setdefault(server, median)
        slower = (median - rest[server]) / rest[server]  # time under load minus time at rest, divided by time at rest
        print(f"{STEPS[step]:>7}  {server:<12}{len(calls) / (SECONDS - SETTLE):>8.1f}{median:>7.0f} ms{percentile(times, 95):>7.0f} ms"
              f"{len(bad) / len(calls):>8.0%}{slower:>+9.0%}  {', '.join(sorted(set(bad)))}".rstrip())
