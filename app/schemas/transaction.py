from datetime import date as Date, datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, field_validator
from app.models.enums import TransactionType


class RecordCreate(BaseModel):
    amount: Decimal
    type: TransactionType
    category: str
    date: Date
    notes: str | None = None

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Amount must be greater than zero")
        return v

    @field_validator("category")
    @classmethod
    def category_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("category cannot be blank")
        return v.strip()


class RecordUpdate(BaseModel):
    amount: Decimal | None = None
    type: TransactionType | None = None
    category: str | None = None
    date: Date | None = None
    notes: str | None = None

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: Decimal | None) -> Decimal | None:
        if v is not None and v <= 0:
            raise ValueError("Amount must be greater than zero")
        return v


class RecordResponse(BaseModel):
    id: UUID
    user_id: UUID
    amount: Decimal
    type: TransactionType
    category: str
    date: Date
    notes: str | None
    created_at: datetime
    updated_at: datetime


class RecordListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    records: list[RecordResponse]


class RecordFilters(BaseModel):
    type: TransactionType | None = None
    category: str | None = None
    date_from: Date | None = None
    date_to: Date | None = None
    page: int = 1
    page_size: int = 20

    @field_validator("page")
    @classmethod
    def page_positive(cls, v: int) -> int:
        if v < 1:
            raise ValueError("page must be >= 1")
        return v

    @field_validator("page_size")
    @classmethod
    def page_size_range(cls, v: int) -> int:
        if not (1 <= v <= 100):
            raise ValueError("page_size must be between 1 and 100")
        return v
