from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.database import Base, engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="FinTrack API",
    description="Finance dashboard backend with RBAC, JWT, and PostgreSQL.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(api_router, prefix="/api")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
