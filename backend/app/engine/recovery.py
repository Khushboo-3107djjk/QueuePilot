from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.retry import compute_retry_delay
from app.models.enums import AttemptStatus, JobStatus, WorkerStatus
from app.models.job import Job, JobAttempt, JobEvent
from app.models.worker import Worker


async def recover_expired_leases(db: AsyncSession) -> int:
    """Recover jobs whose worker lease has expired.

    Returns the number of jobs recovered.
    """
    now = datetime.now(timezone.utc)
    stmt = (
        select(Job)
        .where(
            Job.status == JobStatus.RUNNING,
            Job.lease_expires_at.is_not(None),
            Job.lease_expires_at < now,
        )
        .with_for_update(skip_locked=True)
    )
    expired_jobs = list((await db.execute(stmt)).scalars().all())
    if not expired_jobs:
        return 0

    for job in expired_jobs:
        attempt_stmt = select(JobAttempt).where(
            JobAttempt.job_id == job.id,
            JobAttempt.attempt_number == job.attempt_count,
            JobAttempt.status == AttemptStatus.RUNNING,
        )
        attempt = (await db.execute(attempt_stmt)).scalar_one_or_none()
        if attempt is not None:
            attempt.status = AttemptStatus.TIMED_OUT
            attempt.error = "Worker lease expired"
            attempt.finished_at = now

        job.lease_expires_at = None
        job.locked_by_worker_id = None
        job.last_error = "Worker lease expired"

        if job.attempt_count < job.max_retries:
            backoff_seconds = compute_retry_delay(job.attempt_count)
            job.status = JobStatus.RETRY_SCHEDULED
            job.scheduled_at = now + timedelta(seconds=backoff_seconds)
            event_type = "job.lease_expired_retry"
        else:
            job.status = JobStatus.DEAD_LETTERED
            event_type = "job.lease_expired_dlq"

        db.add(
            JobEvent(
                job_id=job.id,
                event_type=event_type,
                details={"attempt": job.attempt_count, "recovered_at": now.isoformat()},
            )
        )

    await db.commit()
    return len(expired_jobs)


async def mark_stale_workers_offline(db: AsyncSession, timeout_seconds: int = 30) -> int:
    """Mark workers whose last heartbeat is older than timeout_seconds as OFFLINE."""
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=timeout_seconds)
    stmt = select(Worker).where(
        Worker.status != WorkerStatus.OFFLINE,
        Worker.last_heartbeat < cutoff,
    )
    stale_workers = list((await db.execute(stmt)).scalars().all())
    if not stale_workers:
        return 0

    for worker in stale_workers:
        worker.status = WorkerStatus.OFFLINE

    await db.commit()
    return len(stale_workers)
