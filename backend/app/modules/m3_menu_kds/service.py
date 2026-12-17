"""
«control» M3MenuKdsService — Tầng nghiệp vụ Module 3 (Gói C):
  - 3.1 Quản lý danh mục & thực đơn (don_gia > 0, chặn xóa danh mục còn món)
  - 3.2 Cập nhật tình trạng món Còn món / Hết món (QT2) & tồn kho tùy chọn so_luong_con_lai
  - 3.3 & 3.4 Điều phối KDS tách 2 trạm QUAY_BIA (1 chạm) và BEP_NONG (nhận nấu -> ra món)
  - Cài đặt hợp đồng đóng băng IMenuKdsService cho Module 2 (Phục vụ bàn).
"""

from uuid import UUID

from fastapi import HTTPException, status

from app.core.security import CurrentUser, UserRole
from app.modules.m3_menu_kds.repository import IMenuKdsRepository
from app.modules.m3_menu_kds.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    KdsDispatchItemInput,
    KdsStatus,
    KdsTicketResponse,
    MenuAvailabilityPatch,
    MenuItemCreate,
    MenuItemResponse,
    MenuItemUpdate,
    StationType,
)

# Máy trạng thái hợp lệ theo từng trạm chế biến:
# - QUAY_BIA độc lập, hỗ trợ 1 chạm CHO_CHE_BIEN -> DA_RA_MON
# - BEP_NONG bắt buộc đi qua DANG_LAM trước khi DA_RA_MON
_STATION_TRANSITIONS: dict[StationType, dict[KdsStatus, set[KdsStatus]]] = {
    StationType.QUAY_BIA: {
        KdsStatus.CHO_CHE_BIEN: {KdsStatus.DANG_LAM, KdsStatus.DA_RA_MON, KdsStatus.HET_MON, KdsStatus.DA_HUY},
        KdsStatus.DANG_LAM: {KdsStatus.DA_RA_MON, KdsStatus.HET_MON},
    },
    StationType.BEP_NONG: {
        KdsStatus.CHO_CHE_BIEN: {KdsStatus.DANG_LAM, KdsStatus.HET_MON, KdsStatus.DA_HUY},
        KdsStatus.DANG_LAM: {KdsStatus.DA_RA_MON, KdsStatus.HET_MON},
    },
}


class M3MenuKdsService:
    """«control» điều phối nghiệp vụ Thực đơn & KDS, thực thi IMenuKdsService."""

    def __init__(self, repo: IMenuKdsRepository) -> None:
        self._repo = repo

    # =========================================================================
    # 3.1 Danh mục món
    # =========================================================================
    def list_categories(self, active_only: bool = False) -> list[CategoryResponse]:
        return [CategoryResponse(**r) for r in self._repo.list_categories(active_only=active_only)]

    def create_category(self, payload: CategoryCreate) -> CategoryResponse:
        if self._repo.get_category_by_name(payload.ten_danh_muc):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Danh mục '{payload.ten_danh_muc}' đã tồn tại.",
            )
        row = self._repo.create_category(
            {
                "ten_danh_muc": payload.ten_danh_muc,
                "tram_che_bien": payload.tram_che_bien.value,
                "thu_tu": payload.thu_tu,
                "trang_thai": payload.trang_thai,
            }
        )
        return CategoryResponse(**row)

    def update_category(self, ma_danh_muc: UUID, payload: CategoryUpdate) -> CategoryResponse:
        existing = self._repo.get_category(str(ma_danh_muc))
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy danh mục.")

        fields: dict = {}
        if payload.ten_danh_muc is not None:
            dup = self._repo.get_category_by_name(payload.ten_danh_muc)
            if dup and str(dup["ma_danh_muc"]) != str(ma_danh_muc):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Danh mục '{payload.ten_danh_muc}' đã tồn tại.",
                )
            fields["ten_danh_muc"] = payload.ten_danh_muc
        if payload.tram_che_bien is not None:
            fields["tram_che_bien"] = payload.tram_che_bien.value
        if payload.thu_tu is not None:
            fields["thu_tu"] = payload.thu_tu
        if payload.trang_thai is not None:
            fields["trang_thai"] = payload.trang_thai

        updated = self._repo.update_category(str(ma_danh_muc), fields)
        return CategoryResponse(**updated)  # type: ignore[arg-type]

    def delete_category(self, ma_danh_muc: UUID) -> None:
        if not self._repo.get_category(str(ma_danh_muc)):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy danh mục.")
        if self._repo.count_items_in_category(str(ma_danh_muc)) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể xóa danh mục đang còn món ăn (ON DELETE RESTRICT).",
            )
        self._repo.delete_category(str(ma_danh_muc))

    # =========================================================================
    # 3.1 & 3.2 Thực đơn & Tình trạng món (QT2 + tồn kho tùy chọn)
    # =========================================================================
    def list_items(
        self,
        *,
        ma_danh_muc: UUID | None = None,
        tram_che_bien: StationType | None = None,
        con_mon: bool | None = None,
        q: str | None = None,
    ) -> list[MenuItemResponse]:
        rows = self._repo.list_items(
            ma_danh_muc=str(ma_danh_muc) if ma_danh_muc else None,
            tram_che_bien=tram_che_bien.value if tram_che_bien else None,
            con_mon=con_mon,
            q=q,
        )
        return [MenuItemResponse(**r) for r in rows]

    def create_item(self, payload: MenuItemCreate) -> MenuItemResponse:
        if not self._repo.get_category(str(payload.ma_danh_muc)):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Danh mục không tồn tại.")
        if self._repo.get_item_by_code(payload.ma_mon_code):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Mã món '{payload.ma_mon_code}' đã tồn tại.",
            )
        if payload.so_luong_con_lai == 0 and payload.con_mon:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể bật Còn món khi so_luong_con_lai = 0.",
            )

        row = self._repo.create_item(
            {
                "ma_mon_code": payload.ma_mon_code,
                "ten_mon": payload.ten_mon,
                "ma_danh_muc": str(payload.ma_danh_muc),
                "don_vi_tinh": payload.don_vi_tinh,
                "don_gia": payload.don_gia,
                "con_mon": payload.con_mon,
                "so_luong_con_lai": payload.so_luong_con_lai,
                "mo_ta": payload.mo_ta,
            }
        )
        return MenuItemResponse(**row)

    def update_item(self, ma_mon: UUID, payload: MenuItemUpdate) -> MenuItemResponse:
        existing = self._repo.get_item(str(ma_mon))
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy món ăn.")

        fields: dict = {}
        if payload.ten_mon is not None:
            fields["ten_mon"] = payload.ten_mon
        if payload.ma_danh_muc is not None:
            if not self._repo.get_category(str(payload.ma_danh_muc)):
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Danh mục không tồn tại.")
            fields["ma_danh_muc"] = str(payload.ma_danh_muc)
        if payload.don_vi_tinh is not None:
            fields["don_vi_tinh"] = payload.don_vi_tinh
        if payload.don_gia is not None:
            fields["don_gia"] = payload.don_gia
        if "mo_ta" in payload.model_fields_set:
            fields["mo_ta"] = payload.mo_ta

        target_stock = (
            payload.so_luong_con_lai
            if "so_luong_con_lai" in payload.model_fields_set
            else existing.get("so_luong_con_lai")
        )
        target_con_mon = payload.con_mon if payload.con_mon is not None else existing["con_mon"]

        if target_stock == 0:
            if payload.con_mon is True:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cần cập nhật so_luong_con_lai > 0 hoặc bỏ giới hạn tồn trước khi bật Còn món.",
                )
            target_con_mon = False

        if "so_luong_con_lai" in payload.model_fields_set:
            fields["so_luong_con_lai"] = payload.so_luong_con_lai
            fields["con_mon"] = target_con_mon
        elif payload.con_mon is not None:
            fields["con_mon"] = target_con_mon

        updated = self._repo.update_item(str(ma_mon), fields)
        return MenuItemResponse(**updated)  # type: ignore[arg-type]

    def patch_availability(self, ma_mon: UUID, payload: MenuAvailabilityPatch) -> MenuItemResponse:
        existing = self._repo.get_item(str(ma_mon))
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy món ăn.")

        fields: dict = {}
        if payload.clear_stock_limit:
            target_stock = None
            fields["so_luong_con_lai"] = None
        elif "so_luong_con_lai" in payload.model_fields_set:
            target_stock = payload.so_luong_con_lai
            fields["so_luong_con_lai"] = target_stock
        else:
            target_stock = existing.get("so_luong_con_lai")

        target_con_mon = payload.con_mon if payload.con_mon is not None else existing["con_mon"]
        if target_stock == 0:
            if payload.con_mon is True:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cần nhập so_luong_con_lai > 0 hoặc bỏ giới hạn tồn trước khi mở bán lại.",
                )
            target_con_mon = False
        elif payload.so_luong_con_lai is not None and payload.so_luong_con_lai > 0 and payload.con_mon is None:
            target_con_mon = True

        fields["con_mon"] = target_con_mon
        updated = self._repo.update_item(str(ma_mon), fields)
        return MenuItemResponse(**updated)  # type: ignore[arg-type]

    def delete_item(self, ma_mon: UUID) -> None:
        if not self._repo.get_item(str(ma_mon)):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy món ăn.")
        if self._repo.count_tickets_for_item(str(ma_mon)) > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Không thể xóa món đã có phiếu chế biến lịch sử (ON DELETE RESTRICT).",
            )
        self._repo.delete_item(str(ma_mon))

    # =========================================================================
    # Hợp đồng đóng băng IMenuKdsService (backend/app/contracts/menu_kds.py)
    # =========================================================================
    async def get_menu_item_snapshot(self, mon_id: UUID) -> dict:
        item = self._repo.get_item(str(mon_id))
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy món {mon_id} trong thực đơn.",
            )
        stock = item.get("so_luong_con_lai")
        if not item["con_mon"] or (stock is not None and int(stock) <= 0):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vi phạm QT2: Món '{item['ten_mon']}' hiện đã hết món, không thể gọi thêm.",
            )
        return {
            "ma_mon": str(item["ma_mon"]),
            "ma_mon_code": item["ma_mon_code"],
            "ten_mon": item["ten_mon"],
            "don_vi_tinh": item["don_vi_tinh"],
            "don_gia": int(item["don_gia"]),
            "tram_che_bien": item["tram_che_bien"],
            "con_mon": True,
            "so_luong_con_lai": int(stock) if stock is not None else None,
        }

    async def dispatch_order_items(self, don_id: UUID, items: list[dict]) -> list[KdsTicketResponse]:
        parsed_items = [
            it if isinstance(it, KdsDispatchItemInput) else KdsDispatchItemInput(**it)
            for it in items
        ]
        created: list[KdsTicketResponse] = []
        for it in parsed_items:
            existing_ticket = self._repo.get_ticket_by_order_item(str(it.ma_chi_tiet))
            if existing_ticket:
                created.append(KdsTicketResponse(**existing_ticket))
                continue

            item = self._repo.get_item(str(it.ma_mon))
            if not item:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Không tìm thấy món {it.ma_mon} để đẩy KDS.",
                )
            stock = item.get("so_luong_con_lai")
            if not item["con_mon"] or (stock is not None and int(stock) <= 0):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Vi phạm QT2: Món '{item['ten_mon']}' đã hết món.",
                )
            if stock is not None and it.so_luong > int(stock):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Món '{item['ten_mon']}' chỉ còn {stock} {item['don_vi_tinh']}.",
                )

            if stock is not None:
                new_stock = int(stock) - it.so_luong
                self._repo.update_item(
                    str(it.ma_mon),
                    {"so_luong_con_lai": new_stock, "con_mon": new_stock > 0},
                )

            ticket = self._repo.create_ticket(
                {
                    "ma_don": str(don_id),
                    "ma_chi_tiet": str(it.ma_chi_tiet),
                    "ma_mon": str(it.ma_mon),
                    "so_ban": it.so_ban,
                    "dot_goi": it.dot_goi,
                    "so_luong": it.so_luong,
                    "ghi_chu": it.ghi_chu,
                    "tram_che_bien": item["tram_che_bien"],
                    "trang_thai": KdsStatus.CHO_CHE_BIEN.value,
                }
            )
            created.append(KdsTicketResponse(**ticket))
        return created

    # =========================================================================
    # 3.3 & 3.4 Điều phối KDS Quầy bia / Bếp nóng
    # =========================================================================
    def list_tickets(
        self,
        *,
        station: StationType | None = None,
        trang_thai: KdsStatus | None = None,
        include_completed: bool = False,
    ) -> list[KdsTicketResponse]:
        rows = self._repo.list_tickets(
            station=station.value if station else None,
            trang_thai=trang_thai.value if trang_thai else None,
            include_completed=include_completed,
        )
        return [KdsTicketResponse(**r) for r in rows]

    def update_ticket_status(
        self, ma_phieu: UUID, target_status: KdsStatus, actor: CurrentUser
    ) -> KdsTicketResponse:
        ticket = self._repo.get_ticket(str(ma_phieu))
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy phiếu chế biến KDS.",
            )

        current_status = KdsStatus(ticket["trang_thai"])
        station = StationType(ticket["tram_che_bien"])

        if actor.vai_tro == UserRole.PHUC_VU:
            if not (current_status == KdsStatus.CHO_CHE_BIEN and target_status == KdsStatus.DA_HUY):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Phục vụ chỉ được hủy phiếu đang ở trạng thái Chờ chế biến.",
                )

        allowed = _STATION_TRANSITIONS.get(station, {}).get(current_status, set())
        if target_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Không thể chuyển phiếu trạm {station.value} từ "
                    f"{current_status.value} sang {target_status.value}."
                ),
            )

        updated = self._repo.update_ticket_status(
            str(ma_phieu), target_status.value, actor.ma_nv
        )
        if target_status == KdsStatus.HET_MON:
            # QT2: Khóa món trên thực đơn toàn hệ thống; các phiếu CHO_CHE_BIEN cũ giữ nguyên
            self._repo.mark_item_out_of_stock(str(ticket["ma_mon"]))
            updated = self._repo.get_ticket(str(ma_phieu))

        self._repo.sync_order_item_status(str(ticket["ma_chi_tiet"]), target_status.value)
        return KdsTicketResponse(**updated)  # type: ignore[arg-type]
