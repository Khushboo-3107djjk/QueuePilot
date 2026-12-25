from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import JobStatus
from app.models.job import Job, JobEvent
from app.models.queue import Queue
from app.schemas.job import JobSubmitRequest


async def get_or_create_queue(db: AsyncSession, project_id: UUID, queue_name: str) -> Queue:
    stmt = select(Queue).where(Queue.project_id == project_id, Queue.name == queue_name)
    result = await db.execute(stmt)
    queue = result.scalar_one_or_none()
    if queue is None:
        queue = Queue(project_id=project_id, name=queue_name)
        db.add(queue)
        await db.flush()
    return queue


async def submit_job(
    db: AsyncSession, project_id: UUID, request: JobSubmitRequest
) -> tuple[Job, bool]:
    """Submit a new job, returning (job, created).

    If idempotency_key is provided and already exists for this project,
    returns the existing job with created=False.
    """
    if request.idempotency_key:
        existing_stmt = select(Job).where(
            Job.project_id == project_id,
            Job.idempotency_key == request.idempotency_key,
        )
        existing_result = await db.execute(existing_stmt)
        existing_job = existing_result.scalar_one_or_none()
        if existing_job is not None:
            return existing_job, False

    queue = await get_or_create_queue(db, project_id, request.queue_name)
    scheduled_at = request.scheduled_at or datetime.now(timezone.utc)

    job = Job(
        project_id=project_id,
        queue_id=queue.id,
        task_name=request.task_name,
        payload=request.payload,
        status=JobStatus.PENDING,
        priority=request.priority,
        max_retries=request.max_retries,
        idempotency_key=request.idempotency_key,
        scheduled_at=scheduled_at,
    )
    db.add(job)
    await db.flush()

    event = JobEvent(
        job_id=job.id,
        event_type="job.submitted",
        details={
            "queue": request.queue_name,
            "priority": request.priority,
            "idempotency_key": request.idempotency_key,
        },
    )
    db.add(event)
    await db.commit()
    await db.refresh(job)
    return job


async def bulk_replay_dlq(db: AsyncSession, project_id: UUID, limit: int = 100) -> int:
    """Replay up to `limit` dead-lettered jobs for a project."""
    stmt = (
        select(Job)
        .where(Job.project_id == project_id, Job.status == JobStatus.DEAD_LETTERED)
        .order_by(Job.created_at.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    jobs = list((await db.execute(stmt)).scalars().all())
    if not jobs:
        return 0

    now = datetime.now(timezone.utc)
    for job in jobs:
        job.status = JobStatus.PENDING
        job.scheduled_at = now
        job.lease_expires_at = None
        job.locked_by_worker_id = None
        job.completed_at = None
        job.attempt_count = 0
        db.add(
            JobEvent(
                job_id=job.id,
                event_type="job.replayed",
                details={"bulk": True, "replayed_at": now.isoformat()},
            )
        )

    await db.commit()
    return len(jobs), True


async def get_job_detail(db: AsyncSession, project_id: UUID, job_id: UUID) -> Job | None:
    stmt = (
        select(Job)
        .options(selectinload(Job.attempts), selectinload(Job.events))
        .where(Job.id == job_id, Job.project_id == project_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def list_jobs(
    db: AsyncSession,
    project_id: UUID,
    status: JobStatus | None = None,
    task_name: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Job], int]:
    filters = [Job.project_id == project_id]
    if status is not None:
        filters.append(Job.status == status)
    if task_name is not None:
        filters.append(Job.task_name == task_name)

    count_stmt = select(func.count(Job.id)).where(*filters)
    total = (await db.execute(count_stmt)).scalar_one()

    items_stmt = (
        select(Job)
        .where(*filters)
        .order_by(Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list((await db.execute(items_stmt)).scalars().all())
    return items, total


async def replay_job(db: AsyncSession, project_id: UUID, job_id: UUID) -> Job | None:
    """Replay a dead-lettered or failed job by resetting it to PENDING."""
    stmt = select(Job).where(Job.id == job_id, Job.project_id == project_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        return None

    now = datetime.now(timezone.utc)
    job.status = JobStatus.PENDING
    job.scheduled_at = now
    job.lease_expires_at = None
    job.locked_by_worker_id = None
    job.completed_at = None
    job.attempt_count = 0

    db.add(
        JobEvent(
            job_id=job.id,
            event_type="job.replayed",
            details={"replayed_at": now.isoformat()},
        )
    )
    await db.commit()
    await db.refresh(job)
    return job


async def bulk_replay_dlq(db: AsyncSession, project_id: UUID, limit: int = 100) -> int:
    """Replay up to `limit` dead-lettered jobs for a project."""
    stmt = (
        select(Job)
        .where(Job.project_id == project_id, Job.status == JobStatus.DEAD_LETTERED)
        .order_by(Job.created_at.asc())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    jobs = list((await db.execute(stmt)).scalars().all())
    if not jobs:
        return 0

    now = datetime.now(timezone.utc)
    for job in jobs:
        job.status = JobStatus.PENDING
        job.scheduled_at = now
        job.lease_expires_at = None
        job.locked_by_worker_id = None
        job.completed_at = None
        job.attempt_count = 0
        db.add(
            JobEvent(
                job_id=job.id,
                event_type="job.replayed",
                details={"bulk": True, "replayed_at": now.isoformat()},
            )
        )

    await db.commit()
    return len(jobs)
