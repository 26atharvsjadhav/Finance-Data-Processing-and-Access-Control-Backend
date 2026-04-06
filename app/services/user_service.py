from uuid import UUID

from fastapi import HTTPException, status

from app.database import get_client
from app.schemas.user import UserCreate, UserUpdate, UserStatusUpdate, UserResponse, UserListResponse
from app.services.auth_service import hash_password


def _row_to_response(row: dict) -> UserResponse:
    return UserResponse(**row)


def create_user(payload: UserCreate) -> UserResponse:
    db = get_client()

    existing = db.table("users").select("id").eq("email", payload.email).execute()
    if existing.data:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    new_user = {
        "email": payload.email,
        "full_name": payload.full_name,
        "hashed_password": hash_password(payload.password),
        "role": payload.role.value,
        "is_active": True,
    }
    result = db.table("users").insert(new_user).execute()
    return _row_to_response(result.data[0])


def get_user(user_id: UUID) -> UserResponse:
    db = get_client()
    result = db.table("users").select("*").eq("id", str(user_id)).execute()
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _row_to_response(result.data[0])


def list_users(page: int = 1, page_size: int = 20) -> UserListResponse:
    db = get_client()
    offset = (page - 1) * page_size

    count_result = db.table("users").select("id", count="exact").execute()
    total = count_result.count or 0

    result = (
        db.table("users")
        .select("*")
        .order("created_at", desc=True)
        .range(offset, offset + page_size - 1)
        .execute()
    )
    return UserListResponse(total=total, users=[_row_to_response(r) for r in result.data])


def update_user(user_id: UUID, payload: UserUpdate) -> UserResponse:
    db = get_client()

    updates = payload.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided for update")

    if "role" in updates:
        updates["role"] = updates["role"].value

    result = db.table("users").update(updates).eq("id", str(user_id)).execute()
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _row_to_response(result.data[0])


def set_user_status(user_id: UUID, payload: UserStatusUpdate) -> UserResponse:
    db = get_client()
    result = db.table("users").update({"is_active": payload.is_active}).eq("id", str(user_id)).execute()
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _row_to_response(result.data[0])


def delete_user(user_id: UUID) -> None:
    db = get_client()
    result = db.table("users").delete().eq("id", str(user_id)).execute()
    if not result.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
