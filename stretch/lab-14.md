# Lab 14 Stretch Challenge: solution

Goal: a tool `cancel_job` that stops a job while it is still working.

1. In `src/larkspur/jobs.py`, a job can end in a fourth way:

```python
    status: Literal["working", "completed", "failed", "cancelled"] = "working"
```

2. Keep one cancel scope per ticket. In `__init__`:

```python
        self._scopes: dict[str, anyio.CancelScope] = {}
```

3. Above `_run`, the method that stops a job:

```python
    def cancel(self, job_id: str) -> JobStatus | None:
        """Stop a job that is still working; a finished job stays as it is."""
        job = self.get(job_id)
        if job and job.status == "working":
            job.status = "cancelled"
            self._scopes[job_id].cancel()
        return job
```

4. In `_run`, do the work inside the scope:

```python
            with anyio.CancelScope() as self._scopes[job.job_id]:
                job.result = await work(report)
                job.status = "completed"
```

5. In `src/larkspur/servers/dataroom.py`, the tool, below `job_status`:

```python
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False))
    async def cancel_job(job_id: str) -> JobStatus:
        """Stop a background job that is still working."""
        job = jobs.cancel(job_id)
        if job is None:
            raise ToolError("no job with that ticket; it may have expired")
        return job
```

6. A script to try it, `scripts/cancel.py`:

```python
"""Start indexing, then change our mind.  Run:  uv run python scripts/cancel.py"""
import anyio
from mcp import Client, StdioServerParameters


async def main() -> None:
    async with Client(StdioServerParameters(command="uv", args=["run", "larkspur-dataroom"])) as client:
        ticket = {"job_id": (await client.call_tool("start_indexing", {})).structured_content["job_id"]}
        await anyio.sleep(2.5)
        await client.call_tool("cancel_job", ticket)
        await anyio.sleep(2)
        job = (await client.call_tool("job_status", ticket)).structured_content
        print(f"{job['status']} after {job['progress']:.0f} of {job['total']:.0f} documents")


anyio.run(main)
```

Try it:

```bash
uv run python scripts/cancel.py 2>/dev/null
```

```text
cancelled after 2 of 5 documents
```

When a scope is cancelled, the work stops at its next `await`. The line that would say `completed` is skipped, so the ticket keeps the word `cancelled`.
