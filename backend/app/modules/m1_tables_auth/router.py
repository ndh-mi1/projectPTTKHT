"""Router hoàn chỉnh Module 1: Khu vực, Bàn, Đặt bàn & Auth/RBAC (Gói A)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.config import get_settings
from app.core.security import CurrentUser, UserRole, get_current_user, require_roles
from app.modules.m1_tables_auth.repository import LocalSQLiteM1Repository, SupabaseM1Repository
from app.modules.m1_tables_auth.schemas import (
    AreaCreate,
    AreaResponse,
    AreaUpdate,
    BatchTableStatusRequest,
    ExpireOverdueResponse,
    LoginRequest,
    LoginResponse,
    ReservationCreate,
    ReservationResponse,
    ReservationStatus,
    StaffCreate,
    StaffResponse,
    StaffUpdate,
    TableCreate,
    TableResponse,
    TableStatus,
    TableStatusPatch,
    TableUpdate,
)
from app.modules.m1_tables_auth.service import M1TableAuthService
from app.proxies.supabase_auth_proxy import SupabaseAuthProxy

router = APIRouter(tags=["M1 - Khu vực, Bàn, Đặt bàn & Auth"])

_settings = get_settings()
if _settings.is_supabase_auth_enabled and _settings.supabase_service_role_key:
    _default_repo = SupabaseM1Repository(_settings.supabase_url, _settings.supabase_service_role_key)
    _default_proxy = SupabaseAuthProxy(settings=_settings)
else:
    _default_repo = LocalSQLiteM1Repository(_settings.local_db_path)
    _default_proxy = SupabaseAuthProxy(
        settings=_settings,
        local_hash_getter=_default_repo.get_local_password_hash,
        local_hash_setter=_default_repo.save_local_auth_user,
    )
_default_service = M1TableAuthService(repo=_default_repo, auth_proxy=_default_proxy, settings=_settings)


def get_m1_service() -> M1TableAuthService:
    return _default_service


ALL_ROLES = (UserRole.PHUC_VU, UserRole.BEP_QUAY_BIA, UserRole.THU_NGAN, UserRole.QUAN_LY)
FLOOR_ROLES = (UserRole.PHUC_VU, UserRole.THU_NGAN, UserRole.QUAN_LY)


# --- Health endpoints (giữ nguyên hợp đồng Giai đoạn 1) ---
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
    """Endpoint kiểm tra phân quyền chỉ dành cho QUAN_LY."""
    return {"module": "m1_staff", "status": "authorized"}


# --- Auth (UC01) ---
@router.post("/auth/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> LoginResponse:
    """Đăng nhập bằng tên đăng nhập và mật khẩu, cấp Bearer JWT."""
    return service.login(payload)


@router.get("/auth/me")
async def get_me(user: Annotated[CurrentUser, Depends(get_current_user)]) -> dict:
    """Trả về thông tin tài khoản & vai trò hiện tại."""
    return {"user": user.model_dump()}


# --- Staff (UC01 — chỉ QUAN_LY) ---
@router.get("/staff", response_model=list[StaffResponse])
async def list_staff(
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> list[StaffResponse]:
    return service.list_staff()


@router.post("/staff", response_model=StaffResponse, status_code=status.HTTP_201_CREATED)
async def create_staff(
    payload: StaffCreate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> StaffResponse:
    return service.create_staff(payload)


@router.patch("/staff/{staff_id}", response_model=StaffResponse)
async def update_staff(
    staff_id: UUID,
    payload: StaffUpdate,
    actor: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> StaffResponse:
    return service.update_staff(staff_id, payload, actor)


# --- Areas (UC02) ---
@router.get("/areas", response_model=list[AreaResponse])
async def list_areas(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> list[AreaResponse]:
    return service.list_areas()


@router.post("/areas", response_model=AreaResponse, status_code=status.HTTP_201_CREATED)
async def create_area(
    payload: AreaCreate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> AreaResponse:
    return service.create_area(payload)


@router.patch("/areas/{area_id}", response_model=AreaResponse)
async def update_area(
    area_id: UUID,
    payload: AreaUpdate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> AreaResponse:
    return service.update_area(area_id, payload)


@router.delete("/areas/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_area(
    area_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> None:
    service.delete_area(area_id)


# --- Tables (UC02) ---
@router.get("/tables", response_model=list[TableResponse])
async def list_tables(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
    area_id: Annotated[UUID | None, Query()] = None,
    trang_thai: Annotated[TableStatus | None, Query()] = None,
) -> list[TableResponse]:
    return service.list_tables(area_id=area_id, trang_thai=trang_thai)


@router.post("/tables", response_model=TableResponse, status_code=status.HTTP_201_CREATED)
async def create_table(
    payload: TableCreate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> TableResponse:
    return service.create_table(payload)


@router.patch("/tables/{table_id}", response_model=TableResponse)
async def update_table(
    table_id: UUID,
    payload: TableUpdate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> TableResponse:
    return service.update_table(table_id, payload)


@router.delete("/tables/{table_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_table(
    table_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> None:
    service.delete_table(table_id)


@router.patch("/tables/{table_id}/status", response_model=TableResponse)
async def patch_table_status(
    table_id: UUID,
    payload: TableStatusPatch,
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> TableResponse:
    return service.update_table_status(table_id, payload.trang_thai)


@router.post("/tables/batch-status", response_model=list[TableResponse])
async def batch_table_status(
    payload: BatchTableStatusRequest,
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> list[TableResponse]:
    """API hợp đồng mô phỏng fn_m1_set_table_status cho mở bàn, gộp bàn, thanh toán."""
    return service.batch_set_table_status(payload.ban_ids, payload.trang_thai)


# --- Reservations (UC03) ---
@router.get("/reservations", response_model=list[ReservationResponse])
async def list_reservations(
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
    trang_thai: Annotated[ReservationStatus | None, Query()] = None,
) -> list[ReservationResponse]:
    return service.list_reservations(trang_thai=trang_thai)


@router.post("/reservations", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
async def create_reservation(
    payload: ReservationCreate,
    actor: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> ReservationResponse:
    return service.create_reservation(payload, actor)


@router.patch("/reservations/{reservation_id}/check-in", response_model=ReservationResponse)
async def check_in_reservation(
    reservation_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> ReservationResponse:
    return service.check_in_reservation(reservation_id)


@router.patch("/reservations/{reservation_id}/cancel", response_model=ReservationResponse)
async def cancel_reservation(
    reservation_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> ReservationResponse:
    return service.cancel_reservation(reservation_id)


@router.post("/reservations/expire-overdue", response_model=ExpireOverdueResponse)
async def expire_overdue_reservations(
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M1TableAuthService, Depends(get_m1_service)],
) -> ExpireOverdueResponse:
    return service.expire_overdue_reservations()
