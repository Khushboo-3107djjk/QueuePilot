from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import AttemptStatus, JobStatus


class JobSubmitRequest(BaseModel):
    task_name: str = Field(..., min_length=1, max_length=255)
    queue_name: str = Field(default="default", min_length=1, max_length=120)
    payload: dict[str, Any] = Field(default_factory=dict)
    priority: int = Field(default=0, ge=-100, le=100)
    max_retries: int = Field(default=3, ge=0, le=20)
    idempotency_key: str | None = Field(default=None, max_length=255)
    scheduled_at: datetime | None = None


class JobAttemptResponse(BaseModel):
    id: UUID
    attempt_number: int
    status: AttemptStatus
    error: str | None
    duration_ms: int | None
    started_at: datetime
    finished_at: datetime | None

    model_config = {"from_attributes": True}


class JobEventResponse(BaseModel):
    id: UUID
    event_type: str
    details: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class JobResponse(BaseModel):
    id: UUID
    project_id: UUID
    queue_id: UUID
    task_name: str
    payload: dict[str, Any]
    status: JobStatus
    priority: int
    idempotency_key: str | None
    attempt_count: int
    max_retries: int
    last_error: str | None
    scheduled_at: datetime
    lease_expires_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobDetailResponse(JobResponse):
    attempts: list[JobAttemptResponse] = []
    events: list[JobEventResponse] = []


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
    limit: int
    offset: int
