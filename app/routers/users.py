from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import get_current_user, require_roles
from app.models.enums import UserRole
from app.schemas.auth import TokenData
from app.schemas.user import UserCreate, UserUpdate, UserStatusUpdate, UserResponse, UserListResponse
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])

# Only admins can manage users
_admin_only = Depends(require_roles(UserRole.admin))


@router.post(
    "/",
    response_model=UserResponse,
    status_code=201,
    summary="Create a new user (admin only)",
    dependencies=[_admin_only],
)
def create_user(body: UserCreate):
    return user_service.create_user(body)


@router.get(
    "/",
    response_model=UserListResponse,
    summary="List all users (admin only)",
    dependencies=[_admin_only],
)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return user_service.list_users(page=page, page_size=page_size)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get your own profile",
)
def get_me(current_user: TokenData = Depends(get_current_user)):
    return user_service.get_user(UUID(current_user.user_id))


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get a user by ID (admin only)",
    dependencies=[_admin_only],
)
def get_user(user_id: UUID):
    return user_service.get_user(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update a user's name or role (admin only)",
    dependencies=[_admin_only],
)
def update_user(user_id: UUID, body: UserUpdate):
    return user_service.update_user(user_id, body)


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
    summary="Activate or deactivate a user (admin only)",
    dependencies=[_admin_only],
)
def set_user_status(user_id: UUID, body: UserStatusUpdate):
    return user_service.set_user_status(user_id, body)


@router.delete(
    "/{user_id}",
    status_code=204,
    summary="Delete a user (admin only)",
    dependencies=[_admin_only],
)
def delete_user(user_id: UUID):
    user_service.delete_user(user_id)
