"""Interface hợp đồng của Module 2 (Đơn phục vụ & Gọi món)."""

from typing import Protocol
from uuid import UUID


class IOrderService(Protocol):
    async def get_open_order_summary(self, don_id: UUID) -> dict:
        """Trả về thông tin tổng hợp đơn phục vụ đang mở để Thu ngân (M4) tạm tính."""
        ...

    async def close_order_as_paid(self, don_id: UUID) -> None:
        """Đóng đơn phục vụ sau khi thanh toán thành công."""
        ...
