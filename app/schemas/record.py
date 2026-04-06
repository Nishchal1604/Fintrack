from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import EntryType


class RecordBase(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2, max_digits=14)
    entry_type: EntryType
    category: str = Field(min_length=1, max_length=120)
    occurred_on: date
    notes: str | None = Field(default=None, max_length=5000)


class RecordCreate(RecordBase):
    pass


class RecordUpdate(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0, decimal_places=2, max_digits=14)
    entry_type: EntryType | None = None
    category: str | None = Field(default=None, min_length=1, max_length=120)
    occurred_on: date | None = None
    notes: str | None = Field(default=None, max_length=5000)


class RecordRead(BaseModel):
    id: int
    owner_id: int
    amount: Decimal
    entry_type: EntryType
    category: str
    occurred_on: date
    notes: str | None
    currency_code: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaginatedRecords(BaseModel):
    items: list[RecordRead]
    total: int
    page: int
    page_size: int
