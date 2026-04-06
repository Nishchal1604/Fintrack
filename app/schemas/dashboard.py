from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import EntryType
from app.schemas.record import RecordRead


class CategoryTotal(BaseModel):
    category: str
    entry_type: EntryType
    total: Decimal


class TrendPoint(BaseModel):
    period_start: date
    income: Decimal
    expense: Decimal
    net: Decimal


class DashboardSummary(BaseModel):
    currency_code: str
    total_income: Decimal
    total_expense: Decimal
    net_balance: Decimal
    category_totals: list[CategoryTotal]
    as_of_start: date | None = None
    as_of_end: date | None = None


class RecentActivity(BaseModel):
    items: list[RecordRead]
    total: int
    page: int
    page_size: int


class DashboardTrends(BaseModel):
    currency_code: str
    granularity: str
    points: list[TrendPoint]
