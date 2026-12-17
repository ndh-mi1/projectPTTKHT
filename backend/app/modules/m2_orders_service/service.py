"""
«control» M2OrderService — Tầng nghiệp vụ Module 2 (Gói B):
  - 2.1 Mở bàn & Tiếp nhận khách (QT1)
  - 2.2 Ghi nhận gọi món nhiều đợt & tách 2 trạm QUAY_BIA / BEP_NONG (QT2, QT3)
  - 2.3 Điều chỉnh & Hủy món có kiểm soát (Inline Manager Override)
  - 2.4 Chuyển bàn, Gộp bàn / Gộp đơn, Tách bàn / Tách đơn thanh toán tại chỗ (tuân thủ 100% QT1)
  - Triển khai hợp đồng đóng băng IOrderService cho Module 4 (Thu ngân).
"""

from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status

from app.contracts.menu_kds import IMenuKdsService
from app.contracts.table_auth import ITableAuthService
from app.core.security import CurrentUser, UserRole
from app.modules.m1_tables_auth.schemas import LoginRequest, TableStatus
from app.modules.m1_tables_auth.service import M1TableAuthService
from app.modules.m2_orders_service.repository import LocalSQLiteM2Repository, SupabaseM2Repository
from app.modules.m2_orders_service.schemas import (
    AddOrderRoundRequest,
    CancelOrderItemRequest,
    KdsStatus,
    MenuCatalogItemResponse,
    MergeTableRequest,
    OpenOrderRequest,
    OrderDetailResponse,
    OrderItemResponse,
    OrderRoundResponse,
    OrderStatus,
    OrderTableResponse,
    SplitOrderRequest,
    StationType,
    SyncItemStatusRequest,
    TableEventType,
    TableHistoryResponse,
    TransferTableRequest,
    UpdateOrderItemRequest,
)

EXCLUDED_BILLING_STATUSES = {KdsStatus.DA_HUY.value, KdsStatus.HET_MON.value}


class M2MenuKdsAdapter:
    """Adapter nội bộ cài đặt IMenuKdsService (đọc mon_an & tạo phieu_che_bien khớp Rubric_Mapping.md)."""

    def __init__(self, repo: LocalSQLiteM2Repository | SupabaseM2Repository) -> None:
        self._repo = repo

    async def get_menu_item_snapshot(self, mon_id: UUID) -> dict:
        snap = self._repo.get_menu_item_snapshot(str(mon_id))
        if snap is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy món ăn {mon_id} trong thực đơn.",
            )
        con_mon = bool(snap["con_mon"])
        stock = snap.get("so_luong_con_lai")
        if not con_mon or (stock is not None and int(stock) <= 0):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vi phạm QT2: Món '{snap['ten_mon']}' hiện đã hết món, không thể gọi thêm.",
            )
        return {
            "ma_mon": str(snap["ma_mon"]),
            "ma_mon_code": snap["ma_mon_code"],
            "ten_mon": snap["ten_mon"],
            "don_vi_tinh": snap["don_vi_tinh"],
            "don_gia": int(snap["don_gia"]),
            "tram_che_bien": snap["tram_che_bien"],
            "con_mon": True,
            "so_luong_con_lai": int(stock) if stock is not None else None,
        }

    async def dispatch_order_items(self, don_id: UUID, items: list[dict]) -> None:
        self._repo.dispatch_kds_tickets(str(don_id), items)


class M2OrderService:
    """«control» điều phối nghiệp vụ Phân hệ 2 & cài đặt hợp đồng IOrderService."""

    def __init__(
        self,
        repo: LocalSQLiteM2Repository | SupabaseM2Repository,
        table_auth_service: ITableAuthService | M1TableAuthService,
        menu_kds_service: IMenuKdsService | None = None,
    ) -> None:
        self._repo = repo
        self._m1 = table_auth_service
        self._m3: IMenuKdsService = menu_kds_service or M2MenuKdsAdapter(repo)

    # =========================================================================
    # Helpers dựng DTO trả về
    # =========================================================================
    @staticmethod
    def _parse_dt(val: str | datetime | None) -> datetime | None:
        if val is None:
            return None
        if isinstance(val, datetime):
            return val
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    def _build_item_dto(self, row: dict) -> OrderItemResponse:
        so_luong = int(row["so_luong"])
        don_gia = int(row["don_gia_tai_thoi_diem_goi"])
        return OrderItemResponse(
            ma_chi_tiet=UUID(str(row["ma_chi_tiet"])),
            ma_don=UUID(str(row["ma_don"])),
            ma_mon=UUID(str(row["ma_mon"])),
            ten_mon=row["ten_mon_snapshot"],
            don_vi_tinh=row["don_vi_tinh_snapshot"],
            tram_che_bien=StationType(row["tram_che_bien"]),
            dot_goi=int(row["dot_goi"]),
            so_luong=so_luong,
            don_gia_tai_thoi_diem_goi=don_gia,
            thanh_tien=so_luong * don_gia,
            ghi_chu=row.get("ghi_chu"),
            trang_thai=KdsStatus(row["trang_thai"]),
            nguoi_goi=UUID(str(row["nguoi_goi"])) if row.get("nguoi_goi") else None,
            nguoi_duyet_huy=UUID(str(row["nguoi_duyet_huy"])) if row.get("nguoi_duyet_huy") else None,
            ten_nguoi_duyet_huy=row.get("ten_nguoi_duyet_huy"),
            ly_do_huy=row.get("ly_do_huy"),
            thoi_gian_goi=self._parse_dt(row["thoi_gian_goi"]),
            thoi_gian_huy=self._parse_dt(row.get("thoi_gian_huy")),
        )

    def _build_order_detail(self, order_row: dict) -> OrderDetailResponse:
        ma_don = str(order_row["ma_don"])
        table_rows = self._repo.list_order_tables(ma_don, only_active=True)
        item_rows = self._repo.list_order_items(ma_don)

        tables_dto = [
            OrderTableResponse(
                ma_don_ban=UUID(str(t["ma_don_ban"])),
                ma_ban=UUID(str(t["ma_ban"])),
                so_ban=t["so_ban"],
                ten_khu_vuc=t.get("ten_khu_vuc"),
                suc_chua=int(t["suc_chua"]),
                trang_thai_ban=t["trang_thai_ban"],
                la_ban_chinh=bool(t["la_ban_chinh"]),
                dang_phuc_vu=bool(t["dang_phuc_vu"]),
                thoi_gian_gan=self._parse_dt(t["thoi_gian_gan"]),
            )
            for t in table_rows
        ]

        rounds_map: dict[int, list[OrderItemResponse]] = defaultdict(list)
        tong_tien = 0
        tong_mon = 0
        so_bia = 0
        so_bep = 0
        so_huy = 0

        for row in item_rows:
            dto = self._build_item_dto(row)
            rounds_map[dto.dot_goi].append(dto)
            if dto.trang_thai.value in EXCLUDED_BILLING_STATUSES:
                if dto.trang_thai == KdsStatus.DA_HUY:
                    so_huy += 1
            else:
                tong_tien += dto.thanh_tien
                tong_mon += dto.so_luong
                if dto.tram_che_bien == StationType.QUAY_BIA:
                    so_bia += dto.so_luong
                else:
                    so_bep += dto.so_luong

        rounds_dto: list[OrderRoundResponse] = []
        for dot in sorted(rounds_map.keys()):
            dot_items = rounds_map[dot]
            valid_items = [i for i in dot_items if i.trang_thai.value not in EXCLUDED_BILLING_STATUSES]
            rounds_dto.append(
                OrderRoundResponse(
                    dot_goi=dot,
                    thoi_gian_goi=dot_items[0].thoi_gian_goi,
                    so_luong_mon_hop_le=sum(i.so_luong for i in valid_items),
                    tong_tien_dot=sum(i.thanh_tien for i in valid_items),
                    items=dot_items,
                )
            )

        return OrderDetailResponse(
            ma_don=UUID(ma_don),
            ma_don_code=order_row["ma_don_code"],
            ma_nv=UUID(str(order_row["ma_nv"])) if order_row.get("ma_nv") else None,
            ten_nhan_vien=order_row.get("ten_nhan_vien"),
            ma_dat_ban=UUID(str(order_row["ma_dat_ban"])) if order_row.get("ma_dat_ban") else None,
            so_khach=int(order_row["so_khach"]),
            dot_hien_tai=int(order_row["dot_hien_tai"]),
            trang_thai=OrderStatus(order_row["trang_thai"]),
            don_goc_id=UUID(str(order_row["don_goc_id"])) if order_row.get("don_goc_id") else None,
            don_gop_vao_id=UUID(str(order_row["don_gop_vao_id"])) if order_row.get("don_gop_vao_id") else None,
            ghi_chu=order_row.get("ghi_chu"),
            thoi_gian_mo=self._parse_dt(order_row["thoi_gian_mo"]),
            thoi_gian_dong=self._parse_dt(order_row.get("thoi_gian_dong")),
            danh_sach_ban=tables_dto,
            cac_dot_goi=rounds_dto,
            tong_so_mon_hop_le=tong_mon,
            tong_tien_tam_tinh=tong_tien,
            so_mon_quay_bia=so_bia,
            so_mon_bep_nong=so_bep,
            so_mon_da_huy=so_huy,
        )

    def _require_order(self, don_id: UUID) -> dict:
        order = self._repo.get_order(str(don_id))
        if order is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy đơn phục vụ.")
        return order

    def _require_editable_order(self, don_id: UUID) -> dict:
        order = self._require_order(don_id)
        if order["trang_thai"] not in {OrderStatus.DANG_MO.value, OrderStatus.CHO_THANH_TOAN.value}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Đơn {order['ma_don_code']} đã ở trạng thái {order['trang_thai']}, không thể chỉnh sửa.",
            )
        return order

    def _primary_table_label(self, ma_don: str) -> str:
        tables = self._repo.list_order_tables(ma_don, only_active=True)
        if not tables:
            return "TACH-DON"
        return "+".join(t["so_ban"] for t in tables)

    def _verify_manager_override(
        self,
        *,
        actor: CurrentUser,
        username: str | None,
        password: str | None,
    ) -> str:
        """Xác thực quyền Quản lý duyệt hủy món trực tiếp tại chỗ (Inline Manager Override)."""
        if actor.vai_tro == UserRole.QUAN_LY and not username:
            if not actor.ma_nv:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Không xác định được mã nhân viên Quản lý trong phiên đăng nhập.",
                )
            return actor.ma_nv

        if not username or not password:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Món đang chế biến hoặc đã ra bàn — bắt buộc Quản lý nhập tài khoản & mật khẩu xác nhận hủy.",
            )

        if not isinstance(self._m1, M1TableAuthService):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Dịch vụ xác thực Quản lý chưa sẵn sàng.",
            )

        try:
            login_res = self._m1.login(LoginRequest(ten_dang_nhap=username.strip(), mat_khau=password))
        except HTTPException as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Xác thực Quản lý thất bại: tài khoản hoặc mật khẩu không đúng.",
            ) from exc

        if login_res.nhan_vien.vai_tro != UserRole.QUAN_LY:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tài khoản '{username}' không có vai trò QUAN_LY để duyệt hủy món.",
            )
        return str(login_res.nhan_vien.ma_nv)

    # =========================================================================
    # Truy vấn danh sách đơn & thực đơn
    # =========================================================================
    def list_orders(
        self,
        trang_thai: OrderStatus | None = None,
        include_closed: bool = False,
    ) -> list[OrderDetailResponse]:
        rows = self._repo.list_orders(trang_thai=trang_thai, include_closed=include_closed)
        return [self._build_order_detail(r) for r in rows]

    def get_order_detail(self, don_id: UUID) -> OrderDetailResponse:
        return self._build_order_detail(self._require_order(don_id))

    def list_menu_catalog(self, include_unavailable: bool = True) -> list[MenuCatalogItemResponse]:
        rows = self._repo.list_menu_catalog(include_unavailable=include_unavailable)
        return [
            MenuCatalogItemResponse(
                ma_mon=UUID(str(r["ma_mon"])),
                ma_mon_code=r["ma_mon_code"],
                ten_mon=r["ten_mon"],
                ma_danh_muc=UUID(str(r["ma_danh_muc"])),
                ten_danh_muc=r["ten_danh_muc"],
                tram_che_bien=StationType(r["tram_che_bien"]),
                don_vi_tinh=r["don_vi_tinh"],
                don_gia=int(r["don_gia"]),
                con_mon=bool(r["con_mon"]),
                so_luong_con_lai=int(r["so_luong_con_lai"]) if r.get("so_luong_con_lai") is not None else None,
                mo_ta=r.get("mo_ta"),
            )
            for r in rows
        ]

    def list_table_history(self, don_id: UUID) -> list[TableHistoryResponse]:
        self._require_order(don_id)
        rows = self._repo.list_table_history(str(don_id))
        return [
            TableHistoryResponse(
                ma_lich_su=UUID(str(r["ma_lich_su"])),
                loai_bien_dong=TableEventType(r["loai_bien_dong"]),
                ma_don_nguon=UUID(str(r["ma_don_nguon"])),
                ma_don_dich=UUID(str(r["ma_don_dich"])) if r.get("ma_don_dich") else None,
                ma_ban_nguon=UUID(str(r["ma_ban_nguon"])) if r.get("ma_ban_nguon") else None,
                so_ban_nguon=r.get("so_ban_nguon"),
                ma_ban_dich=UUID(str(r["ma_ban_dich"])) if r.get("ma_ban_dich") else None,
                so_ban_dich=r.get("so_ban_dich"),
                nguoi_thuc_hien=UUID(str(r["nguoi_thuc_hien"])) if r.get("nguoi_thuc_hien") else None,
                ten_nguoi_thuc_hien=r.get("ten_nguoi_thuc_hien"),
                chi_tiet=r.get("chi_tiet"),
                thoi_gian=self._parse_dt(r["thoi_gian"]),
            )
            for r in rows
        ]

    # =========================================================================
    # 2.1 Mở bàn & Tiếp nhận khách (Tuân thủ QT1)
    # =========================================================================
    async def open_order(self, payload: OpenOrderRequest, actor: CurrentUser) -> OrderDetailResponse:
        unique_ban_ids = list(dict.fromkeys(payload.ma_ban_ids))

        # Kiểm tra QT1: mọi bàn phải tồn tại, sẵn sàng và chưa thuộc đơn đang mở nào
        available = await self._m1.verify_tables_available(unique_ban_ids)
        if not available:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Vi phạm QT1: Có bàn không ở trạng thái sẵn sàng (TRONG / DA_DAT) để mở đơn mới.",
            )

        table_names: list[str] = []
        for ban_id in unique_ban_ids:
            existing_order = self._repo.get_active_order_for_table(str(ban_id))
            if existing_order is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Vi phạm QT1: Bàn đã thuộc đơn đang mở {existing_order['ma_don_code']}.",
                )
            info = self._repo.get_table_info(str(ban_id))
            if info:
                table_names.append(info["so_ban"])

        # Nếu mở từ phiếu đặt bàn M1, tự động check-in phiếu đặt bàn nếu đang CHO_DEN
        if payload.ma_dat_ban and isinstance(self._m1, M1TableAuthService):
            try:
                self._m1.check_in_reservation(payload.ma_dat_ban)
            except HTTPException:
                pass

        created = self._repo.create_order(
            ma_nv=actor.ma_nv,
            ma_ban_ids=[str(b) for b in unique_ban_ids],
            so_khach=payload.so_khach,
            ma_dat_ban=str(payload.ma_dat_ban) if payload.ma_dat_ban else None,
            ghi_chu=payload.ghi_chu.strip() if payload.ghi_chu else None,
        )

        # Cập nhật trạng thái bàn sang DANG_PHUC_VU qua hợp đồng ITableAuthService (M1)
        await self._m1.set_table_status(unique_ban_ids, TableStatus.DANG_PHUC_VU.value)

        self._repo.add_table_history(
            loai_bien_dong=TableEventType.MO_BAN,
            ma_don_nguon=str(created["ma_don"]),
            ma_ban_nguon=str(unique_ban_ids[0]),
            nguoi_thuc_hien=actor.ma_nv,
            chi_tiet=f"Mở bàn {', '.join(table_names)} ({payload.so_khach} khách)",
        )
        return self._build_order_detail(created)

    # =========================================================================
    # 2.2 Ghi nhận gọi món nhiều đợt (QT2 + QT3 + tách 2 trạm QUAY_BIA / BEP_NONG)
    # =========================================================================
    async def add_order_round(
        self,
        don_id: UUID,
        payload: AddOrderRoundRequest,
        actor: CurrentUser,
    ) -> OrderDetailResponse:
        order = self._require_order(don_id)
        if order["trang_thai"] != OrderStatus.DANG_MO.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Chỉ có thể gọi thêm món khi đơn ở trạng thái DANG_MO (hiện tại: {order['trang_thai']}).",
            )

        # Kiểm tra QT2 và chụp cứng đơn giá QT3 cho từng món trước khi ghi
        requested_by_mon: dict[str, int] = defaultdict(int)
        snapshots: dict[str, dict] = {}
        for req in payload.items:
            mon_key = str(req.ma_mon)
            if mon_key not in snapshots:
                snapshots[mon_key] = await self._m3.get_menu_item_snapshot(req.ma_mon)
            requested_by_mon[mon_key] += req.so_luong

        for mon_key, total_qty in requested_by_mon.items():
            snap = snapshots[mon_key]
            stock = snap.get("so_luong_con_lai")
            if stock is not None and total_qty > stock:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Vi phạm QT2: Món '{snap['ten_mon']}' chỉ còn {stock} {snap['don_vi_tinh']} "
                        f"(yêu cầu gọi {total_qty})."
                    ),
                )

        next_round = int(order["dot_hien_tai"]) + 1
        items_to_save = []
        for req in payload.items:
            snap = snapshots[str(req.ma_mon)]
            items_to_save.append(
                {
                    "ma_mon": req.ma_mon,
                    "ten_mon_snapshot": snap["ten_mon"],
                    "don_vi_tinh_snapshot": snap["don_vi_tinh"],
                    "tram_che_bien": snap["tram_che_bien"],
                    "so_luong": req.so_luong,
                    "don_gia_tai_thoi_diem_goi": snap["don_gia"],
                    "ghi_chu": req.ghi_chu.strip() if req.ghi_chu else None,
                }
            )

        saved_items = self._repo.add_order_items(str(don_id), next_round, items_to_save, actor.ma_nv)
        so_ban_label = self._primary_table_label(str(don_id))

        # Gửi đúng payload hợp đồng M2 -> M3 trong Rubric_Mapping.md
        kds_payload = [
            {
                "ma_chi_tiet": str(it["ma_chi_tiet"]),
                "ma_mon": str(it["ma_mon"]),
                "so_ban": so_ban_label,
                "dot_goi": next_round,
                "so_luong": int(it["so_luong"]),
                "ghi_chu": it.get("ghi_chu"),
            }
            for it in saved_items
        ]
        await self._m3.dispatch_order_items(don_id, kds_payload)

        return self.get_order_detail(don_id)

    # =========================================================================
    # 2.3 Điều chỉnh & Hủy món có kiểm soát (Inline Manager Override)
    # =========================================================================
    def update_order_item(
        self,
        don_id: UUID,
        chi_tiet_id: UUID,
        payload: UpdateOrderItemRequest,
    ) -> OrderDetailResponse:
        self._require_editable_order(don_id)
        item = self._repo.get_order_item(str(chi_tiet_id))
        if item is None or str(item["ma_don"]) != str(don_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy dòng món trong đơn.")

        if item["trang_thai"] != KdsStatus.CHO_CHE_BIEN.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Chỉ được sửa số lượng/ghi chú khi món đang CHO_CHE_BIEN (hiện tại: {item['trang_thai']}).",
            )

        ghi_chu_clean = payload.ghi_chu.strip() if payload.ghi_chu is not None else item.get("ghi_chu")
        self._repo.update_order_item(
            str(chi_tiet_id),
            {"so_luong": payload.so_luong, "ghi_chu": ghi_chu_clean or None},
        )
        self._repo.sync_kds_ticket_for_item(
            str(chi_tiet_id),
            so_luong=payload.so_luong,
            ghi_chu=ghi_chu_clean or None,
        )
        return self.get_order_detail(don_id)

    def cancel_order_item(
        self,
        don_id: UUID,
        chi_tiet_id: UUID,
        payload: CancelOrderItemRequest,
        actor: CurrentUser,
    ) -> OrderDetailResponse:
        self._require_editable_order(don_id)
        item = self._repo.get_order_item(str(chi_tiet_id))
        if item is None or str(item["ma_don"]) != str(don_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy dòng món trong đơn.")

        current_status = item["trang_thai"]
        if current_status in {KdsStatus.DA_HUY.value, KdsStatus.HET_MON.value}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Dòng món đã ở trạng thái {current_status}, không thể hủy lại.",
            )

        ly_do = payload.ly_do_huy.strip()
        if len(ly_do) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Vui lòng nhập lý do hủy món rõ ràng.",
            )

        approver_id: str | None = None
        if current_status in {KdsStatus.DANG_LAM.value, KdsStatus.DA_RA_MON.value}:
            approver_id = self._verify_manager_override(
                actor=actor,
                username=payload.quan_ly_ten_dang_nhap,
                password=payload.quan_ly_mat_khau,
            )

        now_iso = datetime.now(timezone.utc).isoformat()
        self._repo.update_order_item(
            str(chi_tiet_id),
            {
                "trang_thai": KdsStatus.DA_HUY.value,
                "nguoi_duyet_huy": approver_id,
                "ly_do_huy": ly_do,
                "thoi_gian_huy": now_iso,
            },
        )
        self._repo.sync_kds_ticket_for_item(str(chi_tiet_id), trang_thai=KdsStatus.DA_HUY.value)
        return self.get_order_detail(don_id)

    def sync_item_kds_status(
        self,
        don_id: UUID,
        chi_tiet_id: UUID,
        payload: SyncItemStatusRequest,
    ) -> OrderDetailResponse:
        self._require_editable_order(don_id)
        item = self._repo.get_order_item(str(chi_tiet_id))
        if item is None or str(item["ma_don"]) != str(don_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy dòng món trong đơn.")
        if payload.trang_thai == KdsStatus.DA_HUY:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vui lòng dùng chức năng Hủy món có kiểm soát (POST /cancel) để hủy món.",
            )
        self._repo.update_order_item(str(chi_tiet_id), {"trang_thai": payload.trang_thai.value})
        self._repo.sync_kds_ticket_for_item(str(chi_tiet_id), trang_thai=payload.trang_thai.value)
        return self.get_order_detail(don_id)

    # =========================================================================
    # 2.4a Chuyển bàn (Transfer Table)
    # =========================================================================
    async def transfer_table(
        self,
        don_id: UUID,
        payload: TransferTableRequest,
        actor: CurrentUser,
    ) -> OrderDetailResponse:
        order = self._require_editable_order(don_id)
        if payload.ma_ban_nguon == payload.ma_ban_dich:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bàn nguồn và bàn đích không được trùng nhau.")

        active_tables = self._repo.list_order_tables(str(don_id), only_active=True)
        src_link = next((t for t in active_tables if str(t["ma_ban"]) == str(payload.ma_ban_nguon)), None)
        if src_link is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Bàn nguồn không thuộc đơn phục vụ này.",
            )

        dst_info = self._repo.get_table_info(str(payload.ma_ban_dich))
        if dst_info is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bàn đích.")

        if dst_info["trang_thai"] != TableStatus.TRONG.value or self._repo.get_active_order_for_table(str(payload.ma_ban_dich)):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vi phạm QT1: Bàn đích {dst_info['so_ban']} không ở trạng thái TRONG.",
            )

        # Tháo bàn nguồn -> gắn bàn đích
        self._repo.detach_table_from_order(str(don_id), str(payload.ma_ban_nguon))
        self._repo.attach_table_to_order(str(don_id), str(payload.ma_ban_dich), la_ban_chinh=bool(src_link["la_ban_chinh"]))
        self._repo.ensure_primary_table(str(don_id))

        # Cập nhật trạng thái bàn qua M1
        target_table_status = (
            TableStatus.CHO_THANH_TOAN.value
            if order["trang_thai"] == OrderStatus.CHO_THANH_TOAN.value
            else TableStatus.DANG_PHUC_VU.value
        )
        await self._m1.set_table_status([payload.ma_ban_nguon], TableStatus.TRONG.value)
        await self._m1.set_table_status([payload.ma_ban_dich], target_table_status)

        # Cập nhật số bàn trên phiếu KDS đang chờ / đang làm để Bếp/Quầy bia bưng đúng bàn
        new_label = self._primary_table_label(str(don_id))
        for it in self._repo.list_order_items(str(don_id)):
            if it["trang_thai"] in {KdsStatus.CHO_CHE_BIEN.value, KdsStatus.DANG_LAM.value}:
                self._repo.sync_kds_ticket_for_item(str(it["ma_chi_tiet"]), so_ban=new_label)

        note_suffix = f" ({payload.ghi_chu.strip()})" if payload.ghi_chu and payload.ghi_chu.strip() else ""
        self._repo.add_table_history(
            loai_bien_dong=TableEventType.CHUYEN_BAN,
            ma_don_nguon=str(don_id),
            ma_ban_nguon=str(payload.ma_ban_nguon),
            ma_ban_dich=str(payload.ma_ban_dich),
            nguoi_thuc_hien=actor.ma_nv,
            chi_tiet=f"Chuyển đơn {order['ma_don_code']} từ {src_link['so_ban']} sang {dst_info['so_ban']}{note_suffix}",
        )
        return self.get_order_detail(don_id)

    # =========================================================================
    # 2.4b Gộp bàn (Ghép thêm bàn trống HOẶC Gộp 2 đơn đang mở)
    # =========================================================================
    async def merge_tables_or_orders(
        self,
        don_id: UUID,
        payload: MergeTableRequest,
        actor: CurrentUser,
    ) -> OrderDetailResponse:
        target_order = self._require_editable_order(don_id)
        if not payload.ma_ban_them_ids and not payload.ma_don_bi_gop:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cần chọn ít nhất 1 bàn trống muốn ghép thêm hoặc 1 đơn đang mở muốn gộp vào.",
            )

        target_table_status = (
            TableStatus.CHO_THANH_TOAN.value
            if target_order["trang_thai"] == OrderStatus.CHO_THANH_TOAN.value
            else TableStatus.DANG_PHUC_VU.value
        )

        # Trường hợp 1: Ghép thêm bàn trống vào đơn hiện tại
        if payload.ma_ban_them_ids:
            unique_add = list(dict.fromkeys(payload.ma_ban_them_ids))
            added_names: list[str] = []
            for ban_id in unique_add:
                binfo = self._repo.get_table_info(str(ban_id))
                if binfo is None:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy bàn {ban_id}.")
                if binfo["trang_thai"] != TableStatus.TRONG.value or self._repo.get_active_order_for_table(str(ban_id)):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Vi phạm QT1: Bàn {binfo['so_ban']} không trống, không thể ghép thêm.",
                    )
                added_names.append(binfo["so_ban"])

            for ban_id in unique_add:
                self._repo.attach_table_to_order(str(don_id), str(ban_id), la_ban_chinh=False)
            await self._m1.set_table_status(unique_add, target_table_status)

            self._repo.add_table_history(
                loai_bien_dong=TableEventType.GOP_BAN,
                ma_don_nguon=str(don_id),
                ma_ban_dich=str(unique_add[0]),
                nguoi_thuc_hien=actor.ma_nv,
                chi_tiet=f"Ghép thêm bàn {', '.join(added_names)} vào đơn {target_order['ma_don_code']}",
            )

        # Trường hợp 2: Gộp 2 đơn đang mở thành 1 đơn chung (đơn bị gộp -> DA_HUY + don_gop_vao_id)
        if payload.ma_don_bi_gop:
            if payload.ma_don_bi_gop == don_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Không thể tự gộp một đơn vào chính nó.")
            src_order = self._require_editable_order(payload.ma_don_bi_gop)
            src_tables = self._repo.list_order_tables(str(payload.ma_don_bi_gop), only_active=True)
            src_items = self._repo.list_order_items(str(payload.ma_don_bi_gop))

            # Tháo bàn khỏi đơn bị gộp trước để thỏa unique index QT1 khi gắn sang đơn đích
            moved_table_names: list[str] = []
            for st in src_tables:
                self._repo.detach_table_from_order(str(payload.ma_don_bi_gop), str(st["ma_ban"]))
                self._repo.attach_table_to_order(str(don_id), str(st["ma_ban"]), la_ban_chinh=False)
                moved_table_names.append(st["so_ban"])

            # Chuyển toàn bộ món sang đơn đích (giữ nguyên don_gia_tai_thoi_diem_goi theo QT3)
            base_round = int(target_order["dot_hien_tai"])
            max_dot = base_round
            new_label = self._primary_table_label(str(don_id))
            for it in src_items:
                shifted_dot = base_round + int(it["dot_goi"])
                max_dot = max(max_dot, shifted_dot)
                self._repo.move_item_to_order(str(it["ma_chi_tiet"]), str(don_id), new_dot_goi=shifted_dot)
                self._repo.sync_kds_ticket_for_item(str(it["ma_chi_tiet"]), ma_don=str(don_id), so_ban=new_label)

            # Cập nhật số khách & đợt của đơn đích; đóng đơn bị gộp -> DA_HUY + don_gop_vao_id
            self._repo.update_order_fields(
                str(don_id),
                {
                    "so_khach": int(target_order["so_khach"]) + int(src_order["so_khach"]),
                    "dot_hien_tai": max_dot,
                },
            )
            self._repo.update_order_fields(
                str(payload.ma_don_bi_gop),
                {
                    "trang_thai": OrderStatus.DA_HUY.value,
                    "don_gop_vao_id": str(don_id),
                    "thoi_gian_dong": datetime.now(timezone.utc).isoformat(),
                    "ghi_chu": f"Đã gộp vào đơn {target_order['ma_don_code']}",
                },
            )
            if src_tables:
                await self._m1.set_table_status([UUID(str(t["ma_ban"])) for t in src_tables], target_table_status)

            self._repo.add_table_history(
                loai_bien_dong=TableEventType.GOP_BAN,
                ma_don_nguon=str(payload.ma_don_bi_gop),
                ma_don_dich=str(don_id),
                ma_ban_nguon=str(src_tables[0]["ma_ban"]) if src_tables else None,
                nguoi_thuc_hien=actor.ma_nv,
                chi_tiet=(
                    f"Gộp đơn {src_order['ma_don_code']} ({', '.join(moved_table_names)}) "
                    f"vào đơn {target_order['ma_don_code']} ({len(src_items)} dòng món)"
                ),
            )

        return self.get_order_detail(don_id)

    # =========================================================================
    # 2.4c Tách bàn / Tách đơn thanh toán riêng tại chỗ (Tuân thủ 100% QT1)
    # =========================================================================
    async def split_table_or_order(
        self,
        don_id: UUID,
        payload: SplitOrderRequest,
        actor: CurrentUser,
    ) -> dict:
        source_order = self._require_editable_order(don_id)
        source_items = self._repo.list_order_items(str(don_id))
        source_item_map = {str(it["ma_chi_tiet"]): it for it in source_items}
        source_tables = self._repo.list_order_tables(str(don_id), only_active=True)

        # Kiểm tra hợp lệ danh sách món muốn tách
        total_active_qty = sum(
            int(it["so_luong"])
            for it in source_items
            if it["trang_thai"] not in EXCLUDED_BILLING_STATUSES
        )
        split_qty_total = 0
        validated_specs: list[tuple[dict, int]] = []
        seen_ids: set[str] = set()

        for spec in payload.items:
            cid = str(spec.ma_chi_tiet)
            if cid in seen_ids:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Danh sách món tách bị trùng mã chi tiết.")
            seen_ids.add(cid)
            row = source_item_map.get(cid)
            if row is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy dòng món {cid} trong đơn nguồn.")
            if row["trang_thai"] in EXCLUDED_BILLING_STATUSES:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Không thể tách món '{row['ten_mon_snapshot']}' ở trạng thái {row['trang_thai']}.",
                )
            if spec.so_luong_tach > int(row["so_luong"]):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Số lượng tách ({spec.so_luong_tach}) vượt quá số lượng hiện có ({row['so_luong']}) của món '{row['ten_mon_snapshot']}'.",
                )
            validated_specs.append((row, spec.so_luong_tach))
            split_qty_total += spec.so_luong_tach

        if split_qty_total >= total_active_qty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể tách toàn bộ 100% món sang đơn mới (hãy dùng Chuyển bàn hoặc Thanh toán toàn bộ đơn).",
            )

        # Xử lý bàn theo 2 chế độ tách
        target_ban_ids: list[str] = []
        new_order_status = OrderStatus.CHO_THANH_TOAN
        event_type = TableEventType.TACH_DON
        detail_desc = ""

        if payload.kieu_tach == "TACH_BAN":
            if payload.ma_ban_dich is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Chế độ TACH_BAN bắt buộc chọn bàn đích (bàn TRONG hoặc 1 bàn thuộc cụm đã gộp).",
                )
            dst_id_str = str(payload.ma_ban_dich)
            in_source_group = any(str(t["ma_ban"]) == dst_id_str for t in source_tables)
            dst_info = self._repo.get_table_info(dst_id_str)
            if dst_info is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bàn đích để tách.")

            if in_source_group:
                if len(source_tables) < 2:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Đơn nguồn chỉ có 1 bàn, không thể tách chính bàn đó. Hãy chọn bàn TRONG hoặc chế độ TACH_DON_TAI_CHO.",
                    )
                # Tách 1 bàn ra khỏi cụm bàn gộp
                self._repo.detach_table_from_order(str(don_id), dst_id_str)
                self._repo.ensure_primary_table(str(don_id))
            else:
                if dst_info["trang_thai"] != TableStatus.TRONG.value or self._repo.get_active_order_for_table(dst_id_str):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Vi phạm QT1: Bàn đích {dst_info['so_ban']} không ở trạng thái TRONG.",
                    )

            target_ban_ids = [dst_id_str]
            new_order_status = OrderStatus.DANG_MO
            event_type = TableEventType.TACH_BAN
            detail_desc = f"Tách bàn sang {dst_info['so_ban']} ({split_qty_total} phần món)"
        else:
            # TACH_DON_TAI_CHO: tạo đơn con CHO_THANH_TOAN gắn don_goc_id, KHÔNG chiếm bàn vật lý -> tuân thủ 100% QT1
            new_order_status = OrderStatus.CHO_THANH_TOAN
            event_type = TableEventType.TACH_DON
            detail_desc = f"Tách đơn thanh toán riêng tại chỗ từ {source_order['ma_don_code']} ({split_qty_total} phần món)"

        new_order = self._repo.create_order(
            ma_nv=actor.ma_nv,
            ma_ban_ids=target_ban_ids,
            so_khach=payload.so_khach_moi,
            ghi_chu=payload.ghi_chu.strip() if payload.ghi_chu else detail_desc,
            trang_thai=new_order_status,
            don_goc_id=str(don_id),
            dot_hien_tai=1,
        )

        if target_ban_ids:
            await self._m1.set_table_status([UUID(target_ban_ids[0])], TableStatus.DANG_PHUC_VU.value)

        new_label = self._primary_table_label(str(new_order["ma_don"]))
        for row, qty_split in validated_specs:
            orig_qty = int(row["so_luong"])
            if qty_split == orig_qty:
                self._repo.move_item_to_order(str(row["ma_chi_tiet"]), str(new_order["ma_don"]), new_dot_goi=1)
                self._repo.sync_kds_ticket_for_item(
                    str(row["ma_chi_tiet"]),
                    ma_don=str(new_order["ma_don"]),
                    so_ban=new_label,
                )
            else:
                remaining = orig_qty - qty_split
                self._repo.update_order_item(str(row["ma_chi_tiet"]), {"so_luong": remaining})
                self._repo.sync_kds_ticket_for_item(str(row["ma_chi_tiet"]), so_luong=remaining)
                self._repo.clone_item_to_order(row, str(new_order["ma_don"]), qty_split, dot_goi=1)

        self._repo.add_table_history(
            loai_bien_dong=event_type,
            ma_don_nguon=str(don_id),
            ma_don_dich=str(new_order["ma_don"]),
            ma_ban_nguon=str(source_tables[0]["ma_ban"]) if source_tables else None,
            ma_ban_dich=target_ban_ids[0] if target_ban_ids else None,
            nguoi_thuc_hien=actor.ma_nv,
            chi_tiet=detail_desc,
        )

        return {
            "don_nguon": self.get_order_detail(don_id),
            "don_moi": self.get_order_detail(UUID(str(new_order["ma_don"]))),
        }

    # =========================================================================
    # Báo thanh toán (M2 -> M4) & Hợp đồng đóng băng IOrderService
    # =========================================================================
    async def request_checkout(self, don_id: UUID, actor: CurrentUser) -> OrderDetailResponse:
        order = self._require_order(don_id)
        if order["trang_thai"] != OrderStatus.DANG_MO.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Chỉ có thể báo thanh toán khi đơn đang ở trạng thái DANG_MO (hiện tại: {order['trang_thai']}).",
            )
        detail = self._build_order_detail(order)
        if detail.tong_so_mon_hop_le <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Đơn chưa có món hợp lệ nào để yêu cầu thanh toán.",
            )

        self._repo.update_order_fields(str(don_id), {"trang_thai": OrderStatus.CHO_THANH_TOAN.value})
        active_tables = self._repo.list_order_tables(str(don_id), only_active=True)
        if active_tables:
            await self._m1.set_table_status(
                [UUID(str(t["ma_ban"])) for t in active_tables],
                TableStatus.CHO_THANH_TOAN.value,
            )

        self._repo.add_table_history(
            loai_bien_dong=TableEventType.YEU_CAU_THANH_TOAN,
            ma_don_nguon=str(don_id),
            ma_ban_nguon=str(active_tables[0]["ma_ban"]) if active_tables else None,
            nguoi_thuc_hien=actor.ma_nv,
            chi_tiet=f"Báo Thu ngân tạm tính đơn {order['ma_don_code']} — {detail.tong_tien_tam_tinh:,}đ",
        )
        return self.get_order_detail(don_id)

    # --- Hợp đồng IOrderService (backend/app/contracts/orders.py) ---
    async def get_open_order_summary(self, don_id: UUID) -> dict:
        """Trả về thông tin tổng hợp đơn phục vụ đang mở / chờ thanh toán để Thu ngân (M4) tạm tính."""
        detail = self.get_order_detail(don_id)
        if detail.trang_thai not in {OrderStatus.DANG_MO, OrderStatus.CHO_THANH_TOAN}:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Đơn {detail.ma_don_code} không ở trạng thái có thể thanh toán ({detail.trang_thai.value}).",
            )
        return {
            "ma_don": str(detail.ma_don),
            "ma_don_code": detail.ma_don_code,
            "trang_thai": detail.trang_thai.value,
            "so_khach": detail.so_khach,
            "dot_hien_tai": detail.dot_hien_tai,
            "don_goc_id": str(detail.don_goc_id) if detail.don_goc_id else None,
            "danh_sach_ban": [
                {"ma_ban": str(b.ma_ban), "so_ban": b.so_ban, "la_ban_chinh": b.la_ban_chinh}
                for b in detail.danh_sach_ban
            ],
            "items": [
                {
                    "ma_chi_tiet": str(it.ma_chi_tiet),
                    "ma_mon": str(it.ma_mon),
                    "ten_mon": it.ten_mon,
                    "don_vi_tinh": it.don_vi_tinh,
                    "tram_che_bien": it.tram_che_bien.value,
                    "dot_goi": it.dot_goi,
                    "so_luong": it.so_luong,
                    "don_gia": it.don_gia_tai_thoi_diem_goi,
                    "thanh_tien": it.thanh_tien,
                    "trang_thai": it.trang_thai.value,
                }
                for r in detail.cac_dot_goi
                for it in r.items
                if it.trang_thai.value not in EXCLUDED_BILLING_STATUSES
            ],
            "tong_so_mon": detail.tong_so_mon_hop_le,
            "tong_tien_tam_tinh": detail.tong_tien_tam_tinh,
        }

    async def close_order_as_paid(self, don_id: UUID, actor_id: str | None = None) -> None:
        """Đóng đơn phục vụ sau khi thanh toán thành công và giải phóng bàn vật lý về TRONG."""
        order = self._require_order(don_id)
        if order["trang_thai"] == OrderStatus.DA_THANH_TOAN.value:
            return
        if order["trang_thai"] == OrderStatus.DA_HUY.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể thanh toán đơn đã bị hủy/gộp.",
            )

        active_tables = self._repo.list_order_tables(str(don_id), only_active=True)
        now_iso = datetime.now(timezone.utc).isoformat()
        self._repo.update_order_fields(
            str(don_id),
            {"trang_thai": OrderStatus.DA_THANH_TOAN.value, "thoi_gian_dong": now_iso},
        )
        if active_tables:
            await self._m1.set_table_status(
                [UUID(str(t["ma_ban"])) for t in active_tables],
                TableStatus.TRONG.value,
            )

        self._repo.add_table_history(
            loai_bien_dong=TableEventType.DONG_DON,
            ma_don_nguon=str(don_id),
            ma_ban_nguon=str(active_tables[0]["ma_ban"]) if active_tables else None,
            nguoi_thuc_hien=actor_id,
            chi_tiet=f"Đóng đơn {order['ma_don_code']} (DA_THANH_TOAN) và giải phóng bàn về TRONG",
        )
