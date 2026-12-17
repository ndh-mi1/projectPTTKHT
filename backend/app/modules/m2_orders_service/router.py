"""Router hoàn chỉnh Module 2: Mở bàn, Gọi món nhiều đợt, Hủy món & Biến động bàn (Gói B)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.config import get_settings
from app.core.security import CurrentUser, UserRole, require_roles
from app.modules.m1_tables_auth.router import get_m1_service
from app.modules.m2_orders_service.repository import LocalSQLiteM2Repository, SupabaseM2Repository
from app.modules.m2_orders_service.schemas import (
    AddOrderRoundRequest,
    CancelOrderItemRequest,
    MenuCatalogItemResponse,
    MergeTableRequest,
    OpenOrderRequest,
    OrderDetailResponse,
    OrderStatus,
    SplitOrderRequest,
    SyncItemStatusRequest,
    TableHistoryResponse,
    TransferTableRequest,
    UpdateOrderItemRequest,
)
from app.modules.m2_orders_service.service import M2OrderService

router = APIRouter(prefix="/orders", tags=["M2 - Phục vụ bàn & Gọi món"])

_settings = get_settings()
if _settings.is_supabase_auth_enabled and _settings.supabase_service_role_key:
    _default_repo: LocalSQLiteM2Repository | SupabaseM2Repository = SupabaseM2Repository(
        _settings.supabase_url, _settings.supabase_service_role_key
    )
else:
    _default_repo = LocalSQLiteM2Repository(_settings.local_db_path)

_default_service = M2OrderService(repo=_default_repo, table_auth_service=get_m1_service())


def get_m2_service() -> M2OrderService:
    return _default_service


ALL_ROLES = (UserRole.PHUC_VU, UserRole.BEP_QUAY_BIA, UserRole.THU_NGAN, UserRole.QUAN_LY)
SERVICE_ROLES = (UserRole.PHUC_VU, UserRole.QUAN_LY)
FLOOR_ROLES = (UserRole.PHUC_VU, UserRole.THU_NGAN, UserRole.QUAN_LY)
KDS_SYNC_ROLES = (UserRole.BEP_QUAY_BIA, UserRole.QUAN_LY)
CASHIER_ROLES = (UserRole.THU_NGAN, UserRole.QUAN_LY)


# --- Health endpoint (giữ nguyên hợp đồng Stage 1) ---
@router.get("/health")
async def m2_health() -> dict:
    return {"module": "m2_orders_service", "status": "ready"}


# --- Danh mục thực đơn phục vụ màn hình gọi món (đồng bộ trạng thái còn/hết QT2) ---
@router.get("/menu-catalog", response_model=list[MenuCatalogItemResponse])
async def list_menu_catalog(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
    include_unavailable: bool = Query(default=True),
) -> list[MenuCatalogItemResponse]:
    return service.list_menu_catalog(include_unavailable=include_unavailable)


# --- Danh sách & chi tiết đơn phục vụ ---
@router.get("", response_model=list[OrderDetailResponse])
async def list_orders(
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
    trang_thai: OrderStatus | None = Query(default=None),
    include_closed: bool = Query(default=False),
) -> list[OrderDetailResponse]:
    return service.list_orders(trang_thai=trang_thai, include_closed=include_closed)


@router.get("/{don_id}", response_model=OrderDetailResponse)
async def get_order_detail(
    don_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(*ALL_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return service.get_order_detail(don_id)


@router.get("/{don_id}/summary")
async def get_order_summary(
    don_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> dict:
    """Endpoint phơi bày hợp đồng IOrderService.get_open_order_summary cho Thu ngân (M4)."""
    return await service.get_open_order_summary(don_id)


@router.get("/{don_id}/history", response_model=list[TableHistoryResponse])
async def get_order_history(
    don_id: UUID,
    _: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> list[TableHistoryResponse]:
    return service.list_table_history(don_id)


# --- 2.1 Mở bàn & Tiếp nhận khách ---
@router.post("/open", response_model=OrderDetailResponse, status_code=status.HTTP_201_CREATED)
async def open_order(
    payload: OpenOrderRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*SERVICE_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return await service.open_order(payload, actor)


# --- 2.2 Ghi nhận gọi món nhiều đợt ---
@router.post("/{don_id}/rounds", response_model=OrderDetailResponse, status_code=status.HTTP_201_CREATED)
async def add_order_round(
    don_id: UUID,
    payload: AddOrderRoundRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*SERVICE_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return await service.add_order_round(don_id, payload, actor)


# --- 2.3 Điều chỉnh & Hủy món có kiểm soát ---
@router.patch("/{don_id}/items/{chi_tiet_id}", response_model=OrderDetailResponse)
async def update_order_item(
    don_id: UUID,
    chi_tiet_id: UUID,
    payload: UpdateOrderItemRequest,
    _: Annotated[CurrentUser, Depends(require_roles(*SERVICE_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return service.update_order_item(don_id, chi_tiet_id, payload)


@router.post("/{don_id}/items/{chi_tiet_id}/cancel", response_model=OrderDetailResponse)
async def cancel_order_item(
    don_id: UUID,
    chi_tiet_id: UUID,
    payload: CancelOrderItemRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*SERVICE_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return service.cancel_order_item(don_id, chi_tiet_id, payload, actor)


@router.patch("/{don_id}/items/{chi_tiet_id}/status", response_model=OrderDetailResponse)
async def sync_item_kds_status(
    don_id: UUID,
    chi_tiet_id: UUID,
    payload: SyncItemStatusRequest,
    _: Annotated[CurrentUser, Depends(require_roles(*KDS_SYNC_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return service.sync_item_kds_status(don_id, chi_tiet_id, payload)


# --- 2.4 Biến động bàn: Chuyển / Gộp / Tách ---
@router.post("/{don_id}/transfer", response_model=OrderDetailResponse)
async def transfer_table(
    don_id: UUID,
    payload: TransferTableRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*SERVICE_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return await service.transfer_table(don_id, payload, actor)


@router.post("/{don_id}/merge", response_model=OrderDetailResponse)
async def merge_tables_or_orders(
    don_id: UUID,
    payload: MergeTableRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*SERVICE_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return await service.merge_tables_or_orders(don_id, payload, actor)


@router.post("/{don_id}/split")
async def split_table_or_order(
    don_id: UUID,
    payload: SplitOrderRequest,
    actor: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> dict:
    return await service.split_table_or_order(don_id, payload, actor)


# --- Chuyển chờ thanh toán & Đóng đơn sau thanh toán ---
@router.post("/{don_id}/request-checkout", response_model=OrderDetailResponse)
async def request_checkout(
    don_id: UUID,
    actor: Annotated[CurrentUser, Depends(require_roles(*FLOOR_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> OrderDetailResponse:
    return await service.request_checkout(don_id, actor)


@router.post("/{don_id}/close-paid")
async def close_order_as_paid(
    don_id: UUID,
    actor: Annotated[CurrentUser, Depends(require_roles(*CASHIER_ROLES))],
    service: Annotated[M2OrderService, Depends(get_m2_service)],
) -> dict:
    await service.close_order_as_paid(don_id, actor_id=actor.ma_nv)
    return {"ma_don": str(don_id), "trang_thai": OrderStatus.DA_THANH_TOAN.value}
