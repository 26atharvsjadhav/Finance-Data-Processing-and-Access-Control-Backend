from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import require_roles
from app.models.enums import UserRole
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

_viewer_and_above = Depends(require_roles(UserRole.viewer, UserRole.analyst, UserRole.admin))
_analyst_and_above = Depends(require_roles(UserRole.analyst, UserRole.admin))


@router.get(
    "/summary",
    summary="Overall income, expenses, and net balance (all roles)",
    dependencies=[_viewer_and_above],
)
def summary():
    return dashboard_service.get_summary()


@router.get(
    "/categories",
    summary="Per-category totals split by type (all roles)",
    dependencies=[_viewer_and_above],
)
def category_breakdown():
    return dashboard_service.get_category_breakdown()


@router.get(
    "/trends",
    summary="Monthly income/expense trends (analyst/admin)",
    dependencies=[_analyst_and_above],
)
def monthly_trends(months: int = Query(6, ge=1, le=24, description="Number of past months to include")):
    return dashboard_service.get_monthly_trends(months)


@router.get(
    "/recent",
    summary="Recent financial activity (all roles)",
    dependencies=[_viewer_and_above],
)
def recent_activity(limit: int = Query(10, ge=1, le=50)):
    return dashboard_service.get_recent_activity(limit)
