from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.database import Base, engine

OPENAPI_TAGS = [
    {"name": "health", "description": "Process liveness (no auth)."},
    {
        "name": "auth",
        "description": "JWT login. Use `Authorization: Bearer <token>` on protected routes.",
    },
    {
        "name": "users",
        "description": "User CRUD. **admin** role only.",
    },
    {
        "name": "records",
        "description": "Financial entries (INR). **analyst**/**admin** can list/read; **admin** writes and soft-deletes.",
    },
    {
        "name": "dashboard",
        "description": "Aggregates and recent activity. Any authenticated role (**viewer**, **analyst**, **admin**).",
    },
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="FinTrack API",
    description=(
        "Finance dashboard backend: **PostgreSQL**, **SQLAlchemy**, **JWT**, RBAC "
        "(viewer / analyst / admin), paginated lists (max page size **10**), soft delete on records. "
        "Single currency **INR**; reporting uses **`Asia/Kolkata`** for calendar semantics on `occurred_on`. "
        "Human-readable API reference: see `docs/API.md` in the repository."
    ),
    version="0.1.0",
    lifespan=lifespan,
    openapi_tags=OPENAPI_TAGS,
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(api_router, prefix="/api")


@app.get("/health", tags=["health"], summary="Liveness check")
async def health() -> dict[str, str]:
    return {"status": "ok"}
