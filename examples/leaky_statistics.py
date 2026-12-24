"""A practice leak. Somebody wanted a few statistics, and nobody has ever looked at the memory."""
from mcp.server import CallNext, HandlerResult, ServerRequestContext

SEEN = []


async def remember_everything(ctx: ServerRequestContext, call_next: CallNext) -> HandlerResult:
    """Keeps every answer "for the statistics". It works wonderfully, for a few days."""
    result = await call_next(ctx)
    SEEN.append({"method": ctx.method, "answer": result.model_dump_json() if hasattr(result, "model_dump_json") else str(result)})
    return result
