"""Long jobs: start one, get a ticket, and ask later how it is going.

The jobs live in this server process. When the server stops, unfinished jobs stop with it.
"""
import logging
import time
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4

import anyio
from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

Report = Callable[[float, float | None, str | None], Awaitable[None]]  # progress, total, message
Work = Callable[[Report], Awaitable[str]]


class JobStatus(BaseModel):
    """The ticket for one job, and how far the job has come."""

    job_id: str = Field(description="give this to job_status")
    status: Literal["working", "completed", "failed"] = "working"
    progress: float = 0
    total: float | None = None
    message: str | None = None
    result: str | None = Field(default=None, description="the answer, once status is completed")


class JobRegistry:
    """Runs jobs in the background and remembers them for `ttl_seconds` after they ended."""

    def __init__(self, ttl_seconds: float) -> None:
        self.ttl_seconds = ttl_seconds
        self._jobs: dict[str, JobStatus] = {}
        self._ended: dict[str, float] = {}  # when each finished job ended
        self._owner: dict[str, str] = {}  # who started each job
        self._tasks: anyio.abc.TaskGroup | None = None

    @asynccontextmanager
    async def running(self):
        """Open for business: jobs can run until this block ends."""
        async with anyio.create_task_group() as tasks:
            self._tasks = tasks
            yield
            tasks.cancel_scope.cancel()

    def start(self, work: Work, owner: str = "") -> JobStatus:
        """Start `work` in the background and return its ticket at once."""
        job = JobStatus(job_id=str(uuid4()))
        self._jobs[job.job_id] = job
        self._owner[job.job_id] = owner
        self._tasks.start_soon(self._run, job, work)
        return job

    def get(self, job_id: str, owner: str = "") -> JobStatus | None:
        """The job with this ticket, or None if this caller has none (any more)."""
        oldest = time.monotonic() - self.ttl_seconds
        for old in [key for key, ended in self._ended.items() if ended < oldest]:
            del self._ended[old], self._jobs[old], self._owner[old]
        return self._jobs.get(job_id) if self._owner.get(job_id) == owner else None

    def working(self) -> int:
        """How many jobs are running right now."""
        return sum(job.status == "working" for job in self._jobs.values())

    async def _run(self, job: JobStatus, work: Work) -> None:
        async def report(progress: float, total: float | None = None, message: str | None = None) -> None:
            job.progress, job.total, job.message = progress, total, message

        try:
            job.result = await work(report)
            job.status = "completed"
        except Exception:
            log.exception("job %s failed", job.job_id)
            job.status, job.message = "failed", "the job stopped with an error; see the server's log"
        finally:
            self._ended[job.job_id] = time.monotonic()


async def index_documents(documents: list[str], read: Callable[[str], str], pause: float, report: Report) -> str:
    """Go through every document once and count its words, reporting after each one."""
    words = 0
    for number, name in enumerate(sorted(documents), start=1):
        await anyio.sleep(pause)  # stands in for slow work, such as reading a scanned page
        words += len(read(name).split())
        await report(number, len(documents), name)
    return f"indexed {len(documents)} documents, {words} words"
