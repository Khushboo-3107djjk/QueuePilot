from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import generate_api_key, hash_api_key
from app.models.user import ApiKey, Project, User
from app.schemas.project import ProjectCreateRequest, ProjectCreateResponse

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    request: ProjectCreateRequest,
    db: AsyncSession = Depends(get_db),
) -> ProjectCreateResponse:
    """Create a project (and user if needed) and issue an initial API key."""
    user_stmt = select(User).where(User.email == request.owner_email)
    user = (await db.execute(user_stmt)).scalar_one_or_none()
    if user is None:
        user = User(email=request.owner_email, password_hash="dev-placeholder")
        db.add(user)
        await db.flush()

    project = Project(user_id=user.id, name=request.name)
    db.add(project)
    await db.flush()

    raw_key = generate_api_key()
    api_key = ApiKey(
        project_id=project.id,
        name="default",
        key_prefix=raw_key[:12],
        key_hash=hash_api_key(raw_key),
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(project)

    return ProjectCreateResponse(
        project_id=project.id,
        name=project.name,
        api_key=raw_key,
        created_at=project.created_at,
    )
