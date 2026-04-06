from datetime import date

from sqlalchemy import Select, or_, select

from app.models.enums import EntryType
from app.models.financial_record import FinancialRecord


def base_records_select() -> Select:
    return select(FinancialRecord).where(FinancialRecord.deleted_at.is_(None))


def apply_record_filters(
    stmt: Select,
    *,
    entry_type: EntryType | None,
    category: str | None,
    date_from: date | None,
    date_to: date | None,
    search: str | None,
) -> Select:
    if entry_type is not None:
        stmt = stmt.where(FinancialRecord.entry_type == entry_type)
    if category is not None:
        stmt = stmt.where(FinancialRecord.category.ilike(f"%{category}%"))
    if date_from is not None:
        stmt = stmt.where(FinancialRecord.occurred_on >= date_from)
    if date_to is not None:
        stmt = stmt.where(FinancialRecord.occurred_on <= date_to)
    if search:
        stmt = stmt.where(
            or_(
                FinancialRecord.notes.ilike(f"%{search}%"),
                FinancialRecord.category.ilike(f"%{search}%"),
            )
        )
    return stmt
