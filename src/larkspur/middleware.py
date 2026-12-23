"""What happens around every request, whichever tool or document it asks for."""
import logging
import time

import anyio
from mcp import MCPError
from mcp.server import CallNext, HandlerResult, ServerRequestContext
from pydantic import BaseModel, ValidationError

from larkspur.metrics import ANSWER_BYTES, TOOL_CALLS, TOOL_LATENCY
from larkspur.security.auth import caller

log = logging.getLogger(__name__)
RUN_ID = "com.orrinmoor/run-id"  # the agent sends the same value with every call for one question


def how_it_ended(result: HandlerResult) -> str:
    """ok, asked (a person has to say yes first), refused (a tool said no), turned_away (the gate said no),
    failed (a bug of ours), or unknown_tool."""
    answer = result.model_dump(by_alias=True) if isinstance(result, BaseModel) else result or {}
    if answer.get("resultType") == "input_required":
        return "asked"
    if not answer.get("isError"):
        return "ok"
    text = (answer.get("content") or [{}])[0].get("text", "")
    if text.startswith("Unknown tool"):
        return "unknown_tool"
    if text.startswith("Turned away: "):
        return "turned_away"
    return "refused" if ": " in text else "failed"  # a refusal gives its reason after a colon, a crash gives none


def bytes_for_the_model(result: HandlerResult) -> int:
    """How much the model gets to read. About four bytes are one token, in English at least."""
    answer = result.model_dump(by_alias=True) if isinstance(result, BaseModel) else result or {}
    return sum(len((part.get("text") or "").encode()) for part in answer.get("content") or [])


async def record_requests(ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
    """Write one log line per request, and count and time the tool calls."""
    if ctx.request_id is None:  # a notification: nobody waits for an answer
        return await call_next(ctx)
    params = ctx.params or {}
    meta = params.get("_meta") or {}
    started, outcome, size = time.perf_counter(), "error", 0
    try:
        result = await call_next(ctx)
        outcome, size = how_it_ended(result), bytes_for_the_model(result)
        return result
    except MCPError as error:
        outcome = f"error {error.code}"
        raise
    except ValidationError:  # the request does not have the right shape
        outcome = "error -32602"
        raise
    except anyio.get_cancelled_exc_class():  # the client stopped waiting
        outcome = "cancelled"
        raise
    finally:
        seconds = time.perf_counter() - started
        who = caller()
        fields = {
            "run_id": meta.get(RUN_ID),
            "request_id": ctx.request_id,
            "method": ctx.method,
            "outcome": outcome,
            "duration_ms": round(seconds * 1000, 1),
            "client": (meta.get("io.modelcontextprotocol/clientInfo") or {}).get("name"),
            "client_id": who.client_id if who else None,
            "subject": who.subject if who else None,
            "user": who.claims.get("preferred_username") if who and who.claims else None,
            "side": who.claims.get("side") if who and who.claims else None,
        }
        if ctx.method == "tools/call":
            # A made-up name must not become a new row in the metrics, or a caller could fill them up.
            tool = params.get("name") if outcome in ("ok", "asked", "refused", "failed", "cancelled") else "unknown"
            fields["tool"] = params.get("name")
            TOOL_CALLS.labels(tool=tool, outcome=outcome).inc()
            TOOL_LATENCY.labels(tool=tool).observe(seconds)
            ANSWER_BYTES.labels(tool=tool).observe(size)
        log.info("request", extra={"fields": fields})
