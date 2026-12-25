# QueuePilot

Background Job Reliability & Recovery Platform.

## Architecture

- **Backend (`backend/`)**: FastAPI Control Plane & Job Engine (PostgreSQL source of truth with `FOR UPDATE SKIP LOCKED`, Redis for caching/rate limiting, SQLAlchemy 2.0, Alembic).
- **SDKs (`sdk/`)**: Python & Node.js SDKs for submitting jobs and running workers in your own application environment.
- **Frontend (`frontend/`)**: Next.js, TypeScript, Tailwind CSS dashboard.

## Local Development

```bash
cp .env.example .env
docker compose up --build
```

Services:
- Backend API: http://localhost:8000
- Health Check: http://localhost:8000/health
- Frontend Dashboard: http://localhost:3000
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
