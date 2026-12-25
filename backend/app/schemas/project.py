from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    owner_email: str = Field(..., min_length=3, max_length=255)


class ProjectCreateResponse(BaseModel):
    project_id: UUID
    name: str
    api_key: str
    created_at: datetime
