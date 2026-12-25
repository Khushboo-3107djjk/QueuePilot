from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_project
from app.core.database import get_db
from app.engine.dispatcher import (
    claim_next_job,
    complete_job,
    fail_job,
    heartbeat_worker,
    register_worker,
)
from app.models.user import Project
from app.schemas.job import JobResponse
from app.schemas.worker import (
    JobCompleteRequest,
    JobFailRequest,
    WorkerClaimRequest,
    WorkerRegisterRequest,
    WorkerResponse,
)

router = APIRouter(prefix="/workers", tags=["workers"])


@router.post("/register", response_model=WorkerResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: WorkerRegisterRequest,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> WorkerResponse:
    worker = await register_worker(
        db=db,
        project_id=project.id,
        hostname=request.hostname,
        queue_name=request.queue_name,
        concurrency=request.concurrency,
    )
    return WorkerResponse.model_validate(worker)


@router.post("/{worker_id}/heartbeat", response_model=WorkerResponse)
async def heartbeat(
    worker_id: UUID,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> WorkerResponse:
    worker = await heartbeat_worker(db=db, project_id=project.id, worker_id=worker_id)
    if worker is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worker not found")
    return WorkerResponse.model_validate(worker)


@router.post("/{worker_id}/claim", response_model=JobResponse | None)
async def claim(
    worker_id: UUID,
    request: WorkerClaimRequest,
    response: Response,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobResponse | None:
    job = await claim_next_job(
        db=db,
        project_id=project.id,
        worker_id=worker_id,
        queue_name=request.queue_name,
        lease_seconds=request.lease_seconds,
    )
    if job is None:
        response.status_code = status.HTTP_204_NO_CONTENT
        return None
    return JobResponse.model_validate(job)


@router.post("/jobs/{job_id}/complete", response_model=JobResponse)
async def complete(
    job_id: UUID,
    request: JobCompleteRequest,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    job = await complete_job(
        db=db,
        project_id=project.id,
        job_id=job_id,
        duration_ms=request.duration_ms,
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobResponse.model_validate(job)


@router.post("/jobs/{job_id}/fail", response_model=JobResponse)
async def fail(
    job_id: UUID,
    request: JobFailRequest,
    project: Project = Depends(get_current_project),
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    job = await fail_job(
        db=db,
        project_id=project.id,
        job_id=job_id,
        error=request.error,
        duration_ms=request.duration_ms,
        retryable=request.retryable,
    )
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobResponse.model_validate(job)
