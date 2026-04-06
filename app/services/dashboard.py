from datetime import date
from decimal import Decimal

from sqlalchemy import case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.types import DateTime

from app.config import Settings
from app.models.enums import EntryType
from app.models.financial_record import FinancialRecord
from app.schemas.dashboard import CategoryTotal, DashboardSummary, TrendPoint


def _not_deleted():
    return FinancialRecord.deleted_at.is_(None)


async def summary(
    db: AsyncSession,
    settings: Settings,
    *,
    date_from: date | None,
    date_to: date | None,
) -> DashboardSummary:
    income_expr = case((FinancialRecord.entry_type == EntryType.income, FinancialRecord.amount), else_=0)
    expense_expr = case((FinancialRecord.entry_type == EntryType.expense, FinancialRecord.amount), else_=0)

    filters = [_not_deleted()]
    if date_from is not None:
        filters.append(FinancialRecord.occurred_on >= date_from)
    if date_to is not None:
        filters.append(FinancialRecord.occurred_on <= date_to)

    totals_stmt = select(
        func.coalesce(func.sum(income_expr), 0),
        func.coalesce(func.sum(expense_expr), 0),
    ).where(*filters)
    row = (await db.execute(totals_stmt)).one()
    total_income = Decimal(row[0])
    total_expense = Decimal(row[1])

    cat_stmt = (
        select(
            FinancialRecord.category,
            FinancialRecord.entry_type,
            func.coalesce(func.sum(FinancialRecord.amount), 0),
        )
        .where(*filters)
        .group_by(FinancialRecord.category, FinancialRecord.entry_type)
        .order_by(FinancialRecord.category, FinancialRecord.entry_type)
    )
    cat_rows = (await db.execute(cat_stmt)).all()
    category_totals = [
        CategoryTotal(category=r[0], entry_type=r[1], total=Decimal(r[2])) for r in cat_rows
    ]

    return DashboardSummary(
        currency_code=settings.currency_code,
        total_income=total_income,
        total_expense=total_expense,
        net_balance=total_income - total_expense,
        category_totals=category_totals,
        as_of_start=date_from,
        as_of_end=date_to,
    )


async def trends(
    db: AsyncSession,
    settings: Settings,
    *,
    granularity: str,
    date_from: date | None,
    date_to: date | None,
) -> list[TrendPoint]:
    if granularity == "month":
        trunc = "month"
    else:
        trunc = "week"

    period = func.date_trunc(trunc, cast(FinancialRecord.occurred_on, DateTime)).label("period_start")

    income_expr = case((FinancialRecord.entry_type == EntryType.income, FinancialRecord.amount), else_=0)
    expense_expr = case((FinancialRecord.entry_type == EntryType.expense, FinancialRecord.amount), else_=0)

    filters = [_not_deleted()]
    if date_from is not None:
        filters.append(FinancialRecord.occurred_on >= date_from)
    if date_to is not None:
        filters.append(FinancialRecord.occurred_on <= date_to)

    stmt = (
        select(
            period,
            func.coalesce(func.sum(income_expr), 0),
            func.coalesce(func.sum(expense_expr), 0),
        )
        .where(*filters)
        .group_by(period)
        .order_by(period)
    )
    rows = (await db.execute(stmt)).all()
    points: list[TrendPoint] = []
    for r in rows:
        p_start = r[0].date() if hasattr(r[0], "date") else r[0]
        inc = Decimal(r[1])
        exp = Decimal(r[2])
        points.append(TrendPoint(period_start=p_start, income=inc, expense=exp, net=inc - exp))
    return points
