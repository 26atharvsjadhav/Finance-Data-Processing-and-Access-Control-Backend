from uuid import UUID

from fastapi import HTTPException, status

from app.database import get_client
from app.schemas.transaction import RecordCreate, RecordUpdate, RecordFilters, RecordResponse, RecordListResponse


def _row_to_response(row: dict) -> RecordResponse:
    return RecordResponse(**row)


def create_record(payload: RecordCreate, created_by: str) -> RecordResponse:
    db = get_client()
    new_record = {
        "user_id": created_by,
        "amount": str(payload.amount),
        "type": payload.type.value,
        "category": payload.category,
        "date": payload.date.isoformat(),
        "notes": payload.notes,
        "is_deleted": False,
    }
    result = db.table("financial_records").insert(new_record).execute()
    return _row_to_response(result.data[0])


def get_record(record_id: UUID) -> RecordResponse:
    db = get_client()
    result = (
        db.table("financial_records")
        .select("*")
        .eq("id", str(record_id))
        .eq("is_deleted", False)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return _row_to_response(result.data[0])


def list_records(filters: RecordFilters) -> RecordListResponse:
    db = get_client()
    offset = (filters.page - 1) * filters.page_size

    query = db.table("financial_records").select("*", count="exact").eq("is_deleted", False)

    if filters.type:
        query = query.eq("type", filters.type.value)
    if filters.category:
        query = query.ilike("category", f"%{filters.category}%")
    if filters.date_from:
        query = query.gte("date", filters.date_from.isoformat())
    if filters.date_to:
        query = query.lte("date", filters.date_to.isoformat())

    result = query.order("date", desc=True).range(offset, offset + filters.page_size - 1).execute()

    return RecordListResponse(
        total=result.count or 0,
        page=filters.page,
        page_size=filters.page_size,
        records=[_row_to_response(r) for r in result.data],
    )


def update_record(record_id: UUID, payload: RecordUpdate) -> RecordResponse:
    db = get_client()

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided for update")

    if "type" in updates:
        updates["type"] = updates["type"].value
    if "amount" in updates:
        updates["amount"] = str(updates["amount"])
    if "date" in updates:
        updates["date"] = updates["date"].isoformat()

    result = (
        db.table("financial_records")
        .update(updates)
        .eq("id", str(record_id))
        .eq("is_deleted", False)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
    return _row_to_response(result.data[0])


def delete_record(record_id: UUID) -> None:
    """Soft delete — sets is_deleted = True."""
    db = get_client()
    result = (
        db.table("financial_records")
        .update({"is_deleted": True})
        .eq("id", str(record_id))
        .eq("is_deleted", False)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found")
