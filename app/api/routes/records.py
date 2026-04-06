from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, Query, status
from fastapi.routing import APIRouter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import Page, get_page, offset
from app.database import get_db
from app.dependencies import require_roles
from app.models.enums import EntryType, UserRole
from app.models.financial_record import FinancialRecord
from app.models.user import User
from app.schemas.record import PaginatedRecords, RecordCreate, RecordRead, RecordUpdate
from app.services.records_query import apply_record_filters, base_records_select

router = APIRouter()

AdminUser = Annotated[User, Depends(require_roles(UserRole.admin))]
AnalystUser = Annotated[User, Depends(require_roles(UserRole.analyst, UserRole.admin))]


@router.post("", response_model=RecordRead, status_code=status.HTTP_201_CREATED)
async def create_record(
    body: RecordCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current: AdminUser,
) -> FinancialRecord:
    rec = FinancialRecord(
        owner_id=current.id,
        amount=body.amount,
        entry_type=body.entry_type,
        category=body.category.strip(),
        occurred_on=body.occurred_on,
        notes=body.notes,
        currency_code="INR",
    )
    db.add(rec)
    await db.commit()
    await db.refresh(rec)
    return rec


@router.get("", response_model=PaginatedRecords)
async def list_records(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AnalystUser,
    page: Annotated[Page, Depends(get_page)],
    entry_type: EntryType | None = Query(default=None),
    category: str | None = Query(default=None, max_length=120),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
) -> PaginatedRecords:
    stmt = base_records_select()
    stmt = apply_record_filters(
        stmt,
        entry_type=entry_type,
        category=category,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int((await db.execute(count_stmt)).scalar_one())
    stmt = stmt.order_by(FinancialRecord.occurred_on.desc(), FinancialRecord.id.desc())
    stmt = stmt.offset(offset(page)).limit(page.size)
    rows = (await db.execute(stmt)).scalars().all()
    return PaginatedRecords(items=rows, total=total, page=page.page, page_size=page.size)


@router.get("/{record_id}", response_model=RecordRead)
async def get_record(
    record_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AnalystUser,
) -> FinancialRecord:
    result = await db.execute(
        select(FinancialRecord).where(FinancialRecord.id == record_id, FinancialRecord.deleted_at.is_(None))
    )
    rec = result.scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return rec


@router.patch("/{record_id}", response_model=RecordRead)
async def update_record(
    record_id: int,
    body: RecordUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AdminUser,
) -> FinancialRecord:
    result = await db.execute(
        select(FinancialRecord).where(FinancialRecord.id == record_id, FinancialRecord.deleted_at.is_(None))
    )
    rec = result.scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    data = body.model_dump(exclude_unset=True)
    if "category" in data and data["category"] is not None:
        data["category"] = data["category"].strip()
    for k, v in data.items():
        setattr(rec, k, v)
    await db.commit()
    await db.refresh(rec)
    return rec


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_record(
    record_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AdminUser,
) -> None:
    result = await db.execute(
        select(FinancialRecord).where(FinancialRecord.id == record_id, FinancialRecord.deleted_at.is_(None))
    )
    rec = result.scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    rec.deleted_at = datetime.now(timezone.utc)
    await db.commit()


@router.post("/{record_id}/restore", response_model=RecordRead)
async def restore_record(
    record_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: AdminUser,
) -> FinancialRecord:
    result = await db.execute(select(FinancialRecord).where(FinancialRecord.id == record_id))
    rec = result.scalar_one_or_none()
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    if rec.deleted_at is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Record is not deleted")
    rec.deleted_at = None
    await db.commit()
    await db.refresh(rec)
    return rec
