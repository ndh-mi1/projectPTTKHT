"""Router khung cho Module 1: Khu vực, Bàn, Đặt bàn & Auth/RBAC (Gói A)."""

from typing import Annotated
from fastapi import APIRouter, Depends

from app.core.security import CurrentUser, UserRole, get_current_user, require_roles

router = APIRouter(tags=["M1 - Khu vực, Bàn, Đặt bàn & Auth"])


@router.get("/auth/me")
async def get_me(user: Annotated[CurrentUser, Depends(get_current_user)]) -> dict:
    """Trả về thông tin tài khoản & vai trò hiện tại."""
    return {"user": user.model_dump()}


@router.get("/tables/health")
async def m1_tables_health() -> dict:
    return {"module": "m1_tables_auth", "status": "ready"}


@router.get("/reservations/health")
async def m1_reservations_health() -> dict:
    return {"module": "m1_reservations", "status": "ready"}


@router.get("/staff/health")
async def m1_staff_health(
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
) -> dict:
    """Endpoint mẫu kiểm tra phân quyền chỉ dành cho QUAN_LY."""
    return {"module": "m1_staff", "status": "authorized"}
