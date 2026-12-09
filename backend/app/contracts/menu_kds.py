"""Interface hợp đồng của Module 3 (Thực đơn & KDS Bếp/Quầy bia)."""

from typing import Protocol
from uuid import UUID


class IMenuKdsService(Protocol):
    async def get_menu_item_snapshot(self, mon_id: UUID) -> dict:
        """Lấy tên món, đơn giá hiện tại và bộ phận chế biến (QUAY_BIA | BEP_NONG)."""
        ...

    async def dispatch_order_items(self, don_id: UUID, items: list[dict]) -> None:
        """Đẩy danh sách món vừa gọi sang hàng đợi KDS Quầy bia / Bếp nóng."""
        ...
