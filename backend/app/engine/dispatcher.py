from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.retry import compute_retry_delay
from app.models.enums import AttemptStatus, JobStatus, WorkerStatus
from app.models.job import Job, JobAttempt, JobEvent
from app.models.queue import Queue
from app.models.worker import Worker


async def register_worker(
    db: AsyncSession,
    project_id: UUID,
    hostname: str,
    queue_name: str,
    concurrency: int,
) -> Worker:
    worker = Worker(
        project_id=project_id,
        hostname=hostname,
        queue_name=queue_name,
        concurrency=concurrency,
        status=WorkerStatus.ACTIVE,
        last_heartbeat=datetime.now(timezone.utc),
    )
    db.add(worker)
    await db.commit()
    await db.refresh(worker)
    return worker


async def heartbeat_worker(
    db: AsyncSession,
    project_id: UUID,
    worker_id: UUID,
) -> Worker | None:
    stmt = select(Worker).where(Worker.id == worker_id, Worker.project_id == project_id)
    worker = (await db.execute(stmt)).scalar_one_or_none()
    if worker is None:
        return None
    worker.last_heartbeat = datetime.now(timezone.utc)
    worker.status = WorkerStatus.ACTIVE
    await db.commit()
    await db.refresh(worker)
    return worker


async def claim_next_job(
    db: AsyncSession,
    project_id: UUID,
    worker_id: UUID,
    queue_name: str,
    lease_seconds: int = 30,
) -> Job | None:
    """Atomically claim the highest-priority due job using FOR UPDATE SKIP LOCKED."""
    now = datetime.now(timezone.utc)

    queue_stmt = select(Queue).where(Queue.project_id == project_id, Queue.name == queue_name)
    queue = (await db.execute(queue_stmt)).scalar_one_or_none()
    if queue is None:
        return None

    claim_stmt = (
        select(Job)
        .where(
            Job.project_id == project_id,
            Job.queue_id == queue.id,
            Job.status.in_([JobStatus.PENDING, JobStatus.RETRY_SCHEDULED]),
            Job.scheduled_at <= now,
        )
        .order_by(Job.priority.desc(), Job.scheduled_at.asc(), Job.created_at.asc())
        .limit(1)
        .with_for_update(skip_locked=True)
    )

    job = (await db.execute(claim_stmt)).scalar_one_or_none()
    if job is None:
        return None

    job.status = JobStatus.RUNNING
    job.attempt_count += 1
    job.locked_by_worker_id = worker_id
    job.lease_expires_at = now + timedelta(seconds=lease_seconds)

    attempt = JobAttempt(
        job_id=job.id,
        worker_id=worker_id,
        attempt_number=job.attempt_count,
        status=AttemptStatus.RUNNING,
        started_at=now,
    )
    event = JobEvent(
        job_id=job.id,
        event_type="job.claimed",
        details={"worker_id": str(worker_id), "attempt": job.attempt_count},
    )
    db.add(attempt)
    db.add(event)
    await db.commit()
    await db.refresh(job)
    return job


async def complete_job(
    db: AsyncSession,
    project_id: UUID,
    job_id: UUID,
    duration_ms: int | None = None,
) -> Job | None:
    now = datetime.now(timezone.utc)
    stmt = select(Job).where(Job.id == job_id, Job.project_id == project_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        return None

    job.status = JobStatus.COMPLETED
    job.completed_at = now
    job.lease_expires_at = None
    job.locked_by_worker_id = None

    attempt_stmt = (
        select(JobAttempt)
        .where(JobAttempt.job_id == job.id, JobAttempt.attempt_number == job.attempt_count)
    )
    attempt = (await db.execute(attempt_stmt)).scalar_one_or_none()
    if attempt is not None:
        attempt.status = AttemptStatus.SUCCEEDED
        attempt.finished_at = now
        attempt.duration_ms = duration_ms

    db.add(JobEvent(job_id=job.id, event_type="job.completed", details={"duration_ms": duration_ms}))
    await db.commit()
    await db.refresh(job)
    return job


async def fail_job(
    db: AsyncSession,
    project_id: UUID,
    job_id: UUID,
    error: str,
    duration_ms: int | None = None,
    retryable: bool = True,
) -> Job | None:
    now = datetime.now(timezone.utc)
    stmt = select(Job).where(Job.id == job_id, Job.project_id == project_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        return None

    job.last_error = error
    job.lease_expires_at = None
    job.locked_by_worker_id = None

    attempt_stmt = (
        select(JobAttempt)
        .where(JobAttempt.job_id == job.id, JobAttempt.attempt_number == job.attempt_count)
    )
    attempt = (await db.execute(attempt_stmt)).scalar_one_or_none()
    if attempt is not None:
        attempt.status = AttemptStatus.FAILED
        attempt.error = error
        attempt.finished_at = now
        attempt.duration_ms = duration_ms

    if retryable and job.attempt_count < job.max_retries:
        backoff_seconds = compute_retry_delay(job.attempt_count)
        job.status = JobStatus.RETRY_SCHEDULED
        job.scheduled_at = now + timedelta(seconds=backoff_seconds)
        event_type = "job.retry_scheduled"
        details = {"error": error, "next_retry_in_seconds": backoff_seconds}
    else:
        job.status = JobStatus.DEAD_LETTERED
        event_type = "job.dead_lettered"
        details = {"error": error, "attempts": job.attempt_count}

    db.add(JobEvent(job_id=job.id, event_type=event_type, details=details))
    await db.commit()
    await db.refresh(job)
    return job
