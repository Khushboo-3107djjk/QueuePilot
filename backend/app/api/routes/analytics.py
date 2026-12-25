from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_project
from app.core.database import get_db
from app.models.enums import AttemptStatus, JobStatus, WorkerStatus
from app.models.job import Job, JobAttempt
from app.models.user import Project
from app.models.worker import Worker

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
async def get_analytics_summary(
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Return job status counts, success rate, avg/p95 duration, and worker health."""
    status_stmt = (
        select(Job.status, func.count(Job.id))
        .where(Job.project_id == project.id)
        .group_by(Job.status)
    )
    status_rows = (await db.execute(status_stmt)).all()
    counts = {s.value: 0 for s in JobStatus}
    for status_val, count in status_rows:
        counts[status_val.value] = count

    total_jobs = sum(counts.values())
    completed = counts[JobStatus.COMPLETED.value]
    dead_lettered = counts[JobStatus.DEAD_LETTERED.value]
    terminal = completed + dead_lettered
    success_rate = round((completed / terminal) * 100, 2) if terminal > 0 else 100.0

    dur_stmt = (
        select(
            func.avg(JobAttempt.duration_ms),
            func.percentile_cont(0.95).within_group(JobAttempt.duration_ms),
        )
        .join(Job, JobAttempt.job_id == Job.id)
        .where(
            Job.project_id == project.id,
            JobAttempt.status == AttemptStatus.SUCCEEDED,
            JobAttempt.duration_ms.is_not(None),
        )
    )
    avg_ms, p95_ms = (await db.execute(dur_stmt)).one()

    worker_stmt = (
        select(Worker.status, func.count(Worker.id))
        .where(Worker.project_id == project.id)
        .group_by(Worker.status)
    )
    worker_rows = (await db.execute(worker_stmt)).all()
    workers = {w.value: 0 for w in WorkerStatus}
    for w_status, count in worker_rows:
        workers[w_status.value] = count

    return {
        "total_jobs": total_jobs,
        "jobs_by_status": counts,
        "success_rate_percent": success_rate,
        "avg_duration_ms": round(float(avg_ms), 2) if avg_ms is not None else None,
        "p95_duration_ms": round(float(p95_ms), 2) if p95_ms is not None else None,
        "workers": workers,
    }
