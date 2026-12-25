from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import WorkerStatus


class WorkerRegisterRequest(BaseModel):
    hostname: str = Field(..., min_length=1, max_length=255)
    queue_name: str = Field(default="default", min_length=1, max_length=120)
    concurrency: int = Field(default=1, ge=1, le=100)


class WorkerResponse(BaseModel):
    id: UUID
    project_id: UUID
    hostname: str
    queue_name: str
    status: WorkerStatus
    concurrency: int
    last_heartbeat: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkerClaimRequest(BaseModel):
    queue_name: str = Field(default="default", min_length=1, max_length=120)
    lease_seconds: int = Field(default=30, ge=5, le=3600)


class JobCompleteRequest(BaseModel):
    duration_ms: int | None = Field(default=None, ge=0)


class JobFailRequest(BaseModel):
    error: str = Field(..., min_length=1)
    duration_ms: int | None = Field(default=None, ge=0)
    retryable: bool = Field(default=True)
