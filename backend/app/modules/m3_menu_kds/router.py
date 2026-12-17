"""Router hoàn chỉnh Module 3: Thực đơn & Điều phối KDS Bếp nóng / Quầy bia (Gói C)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.config import get_settings
from app.core.security import CurrentUser, UserRole, require_roles
from app.modules.m3_menu_kds.repository import LocalSQLiteM3Repository, SupabaseM3Repository
from app.modules.m3_menu_kds.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    KdsDispatchRequest,
    KdsStatus,
    KdsStatusUpdateRequest,
    KdsTicketResponse,
    MenuAvailabilityPatch,
    MenuItemCreate,
    MenuItemResponse,
    MenuItemUpdate,
    StationType,
)
from app.modules.m3_menu_kds.service import M3MenuKdsService

router = APIRouter(tags=["M3 - Thực đơn & KDS Bếp/Quầy bia"])

_settings = get_settings()
if _settings.is_supabase_auth_enabled and _settings.supabase_service_role_key:
    _default_repo: LocalSQLiteM3Repository | SupabaseM3Repository = SupabaseM3Repository(
        _settings.supabase_url, _settings.supabase_service_role_key
    )
else:
    _default_repo = LocalSQLiteM3Repository(_settings.local_db_path)

_default_service = M3MenuKdsService(repo=_default_repo)


def get_m3_service() -> M3MenuKdsService:
    return _default_service


ALL_ROLES = (UserRole.PHUC_VU, UserRole.BEP_QUAY_BIA, UserRole.THU_NGAN, UserRole.QUAN_LY)
KDS_STAFF_ROLES = (UserRole.BEP_QUAY_BIA, UserRole.QUAN_LY)
KDS_TRANSITION_ROLES = (UserRole.BEP_QUAY_BIA, UserRole.QUAN_LY, UserRole.PHUC_VU)
DISPATCH_ROLES = (UserRole.PHUC_VU, UserRole.QUAN_LY)


# --- Health endpoints (giữ nguyên hợp đồng Stage 1) ---
@router.get("/menu/health")
async def m3_menu_health() -> dict:
    return {"module": "m3_menu", "status": "ready"}


@router.get("/kds/health")
async def m3_kds_health() -> dict:
    return {"module": "m3_kds", "status": "ready"}


# --- 3.1 Quản lý Danh mục món ---
@router.get("/menu/categories", response_model=list[CategoryResponse])
async def list_categories(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
    active_only: bool = Query(default=False),
) -> list[CategoryResponse]:
    return service.list_categories(active_only=active_only)


@router.post(
    "/menu/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_category(
    payload: CategoryCreate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> CategoryResponse:
    return service.create_category(payload)


@router.patch("/menu/categories/{ma_danh_muc}", response_model=CategoryResponse)
async def update_category(
    ma_danh_muc: UUID,
    payload: CategoryUpdate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> CategoryResponse:
    return service.update_category(ma_danh_muc, payload)


@router.delete("/menu/categories/{ma_danh_muc}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    ma_danh_muc: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> None:
    service.delete_category(ma_danh_muc)


# --- 3.1 & 3.2 Quản lý Thực đơn & Tình trạng món ---
@router.get("/menu/items", response_model=list[MenuItemResponse])
async def list_menu_items(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
    ma_danh_muc: UUID | None = Query(default=None),
    tram_che_bien: StationType | None = Query(default=None),
    con_mon: bool | None = Query(default=None),
    q: str | None = Query(default=None),
) -> list[MenuItemResponse]:
    return service.list_items(
        ma_danh_muc=ma_danh_muc,
        tram_che_bien=tram_che_bien,
        con_mon=con_mon,
        q=q,
    )


@router.post(
    "/menu/items",
    response_model=MenuItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_menu_item(
    payload: MenuItemCreate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> MenuItemResponse:
    return service.create_item(payload)


@router.patch("/menu/items/{ma_mon}", response_model=MenuItemResponse)
async def update_menu_item(
    ma_mon: UUID,
    payload: MenuItemUpdate,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> MenuItemResponse:
    return service.update_item(ma_mon, payload)


@router.patch("/menu/items/{ma_mon}/availability", response_model=MenuItemResponse)
async def patch_menu_item_availability(
    ma_mon: UUID,
    payload: MenuAvailabilityPatch,
    _: Annotated[CurrentUser, Depends(require_roles(*KDS_STAFF_ROLES))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> MenuItemResponse:
    """Cho phép Bếp/Quầy bia và Quản lý bật/tắt Còn món & cập nhật tồn kho tùy chọn."""
    return service.patch_availability(ma_mon, payload)


@router.delete("/menu/items/{ma_mon}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_menu_item(
    ma_mon: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.QUAN_LY))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> None:
    service.delete_item(ma_mon)


# --- 3.3 & 3.4 Điều phối KDS Quầy bia & Bếp nóng ---
@router.get("/kds/tickets", response_model=list[KdsTicketResponse])
async def list_kds_tickets(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
    station: StationType | None = Query(default=None),
    trang_thai: KdsStatus | None = Query(default=None),
    include_completed: bool = Query(default=False),
) -> list[KdsTicketResponse]:
    return service.list_tickets(
        station=station,
        trang_thai=trang_thai,
        include_completed=include_completed,
    )


@router.post(
    "/kds/dispatch",
    response_model=list[KdsTicketResponse],
    status_code=status.HTTP_201_CREATED,
)
async def dispatch_kds_tickets(
    payload: KdsDispatchRequest,
    _: Annotated[CurrentUser, Depends(require_roles(*DISPATCH_ROLES))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> list[KdsTicketResponse]:
    return await service.dispatch_order_items(
        payload.ma_don,
        [it.model_dump() for it in payload.items],
    )


@router.patch("/kds/tickets/{ma_phieu}/status", response_model=KdsTicketResponse)
async def update_kds_ticket_status(
    ma_phieu: UUID,
    payload: KdsStatusUpdateRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*KDS_TRANSITION_ROLES))],
    service: Annotated[M3MenuKdsService, Depends(get_m3_service)],
) -> KdsTicketResponse:
    return service.update_ticket_status(ma_phieu, payload.trang_thai, actor)
