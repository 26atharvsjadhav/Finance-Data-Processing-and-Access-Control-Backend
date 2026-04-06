from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import get_current_user, require_roles
from app.models.enums import UserRole, TransactionType
from app.schemas.auth import TokenData
from app.schemas.transaction import (
    RecordCreate,
    RecordUpdate,
    RecordFilters,
    RecordResponse,
    RecordListResponse,
)
from app.services import transaction_service

router = APIRouter(prefix="/records", tags=["Financial Records"])

# Shorthands for common role sets
_viewer_and_above = Depends(require_roles(UserRole.viewer, UserRole.analyst, UserRole.admin))
_analyst_and_above = Depends(require_roles(UserRole.analyst, UserRole.admin))
_admin_only = Depends(require_roles(UserRole.admin))


@router.post(
    "/",
    response_model=RecordResponse,
    status_code=201,
    summary="Create a financial record (analyst/admin)",
)
def create_record(
    body: RecordCreate,
    current_user: TokenData = Depends(require_roles(UserRole.analyst, UserRole.admin)),
):
    return transaction_service.create_record(body, created_by=current_user.user_id)


@router.get(
    "/",
    response_model=RecordListResponse,
    summary="List financial records with optional filters (all roles)",
    dependencies=[_viewer_and_above],
)
def list_records(
    type: TransactionType | None = Query(None),
    category: str | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    filters = RecordFilters(
        type=type,
        category=category,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )
    return transaction_service.list_records(filters)


@router.get(
    "/{record_id}",
    response_model=RecordResponse,
    summary="Get a single record by ID (all roles)",
    dependencies=[_viewer_and_above],
)
def get_record(record_id: UUID):
    return transaction_service.get_record(record_id)


@router.patch(
    "/{record_id}",
    response_model=RecordResponse,
    summary="Update a financial record (analyst/admin)",
    dependencies=[_analyst_and_above],
)
def update_record(record_id: UUID, body: RecordUpdate):
    return transaction_service.update_record(record_id, body)


@router.delete(
    "/{record_id}",
    status_code=204,
    summary="Soft-delete a financial record (admin only)",
    dependencies=[_admin_only],
)
def delete_record(record_id: UUID):
    transaction_service.delete_record(record_id)
