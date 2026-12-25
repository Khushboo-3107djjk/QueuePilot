from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_project
from app.core.database import get_db
from app.models.enums import JobStatus
from app.models.user import Project
from app.schemas.job import (
    JobDetailResponse,
    JobListResponse,
    JobResponse,
    JobSubmitRequest,
)
from app.services.job_service import (
    bulk_replay_dlq,
    get_job_detail,
    list_jobs,
    replay_job,
    submit_job,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    request: JobSubmitRequest,
    response: Response,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    """Submit a new background job (idempotent when idempotency_key is provided)."""
    job, created = await submit_job(db, project.id, request)
    if not created:
        response.status_code = status.HTTP_200_OK
    return JobResponse.model_validate(job)


@router.get("", response_model=JobListResponse)
async def get_jobs(
    status_filter: JobStatus | None = Query(default=None, alias="status"),
    task_name: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobListResponse:
    """List jobs for the authenticated project with pagination and filters."""
    items, total = await list_jobs(
        db=db,
        project_id=project.id,
        status=status_filter,
        task_name=task_name,
        limit=limit,
        offset=offset,
    )
    return JobListResponse(
        items=[JobResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/dlq", response_model=JobListResponse)
async def get_dlq_jobs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobListResponse:
    """List dead-lettered jobs for the authenticated project."""
    items, total = await list_jobs(
        db=db,
        project_id=project.id,
        status=JobStatus.DEAD_LETTERED,
        limit=limit,
        offset=offset,
    )
    return JobListResponse(
        items=[JobResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/dlq/replay")
async def replay_dlq(
    limit: int = Query(default=100, ge=1, le=500),
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    """Bulk-replay dead-lettered jobs for the authenticated project."""
    replayed_count = await bulk_replay_dlq(db=db, project_id=project.id, limit=limit)
    return {"replayed": replayed_count}


@router.get("/{job_id}", response_model=JobDetailResponse)
async def get_job(
    job_id: UUID,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobDetailResponse:
    """Inspect a single job including its attempts and event history."""
    job = await get_job_detail(db, project.id, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobDetailResponse.model_validate(job)


@router.post("/{job_id}/replay", response_model=JobResponse)
async def replay(
    job_id: UUID,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    """Replay a failed or dead-lettered job."""
    job = await replay_job(db, project.id, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobResponse.model_validate(job)
