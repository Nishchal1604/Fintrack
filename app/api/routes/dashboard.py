from datetime import date
from typing import Annotated, Literal

from fastapi import Depends, Query
from fastapi.routing import APIRouter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core.pagination import Page, get_page, offset
from app.database import get_db
from app.dependencies import get_current_user
from app.models.financial_record import FinancialRecord
from app.models.user import User
from app.schemas.dashboard import DashboardSummary, DashboardTrends, RecentActivity
from app.schemas.record import RecordRead
from app.services.dashboard import summary as summary_service
from app.services.dashboard import trends as trends_service

router = APIRouter()

AuthUser = Annotated[User, Depends(get_current_user)]


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AuthUser,
    settings: Annotated[Settings, Depends(get_settings)],
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
) -> DashboardSummary:
    return await summary_service(db, settings, date_from=date_from, date_to=date_to)


@router.get("/recent", response_model=RecentActivity)
async def recent_activity(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AuthUser,
    page: Annotated[Page, Depends(get_page)],
) -> RecentActivity:
    stmt = select(FinancialRecord).where(FinancialRecord.deleted_at.is_(None))
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int((await db.execute(count_stmt)).scalar_one())
    stmt = stmt.order_by(FinancialRecord.occurred_on.desc(), FinancialRecord.id.desc())
    stmt = stmt.offset(offset(page)).limit(page.size)
    rows = (await db.execute(stmt)).scalars().all()
    return RecentActivity(
        items=[RecordRead.model_validate(r) for r in rows],
        total=total,
        page=page.page,
        page_size=page.size,
    )


@router.get("/trends", response_model=DashboardTrends)
async def dashboard_trends(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AuthUser,
    settings: Annotated[Settings, Depends(get_settings)],
    granularity: Literal["week", "month"] = Query(default="month"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
) -> DashboardTrends:
    points = await trends_service(
        db, settings, granularity=granularity, date_from=date_from, date_to=date_to
    )
    return DashboardTrends(currency_code=settings.currency_code, granularity=granularity, points=points)
