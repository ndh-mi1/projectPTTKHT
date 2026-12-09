"""Interface hợp đồng của Module 4 (Thu ngân, Hóa đơn & Báo cáo)."""

from typing import Protocol
from uuid import UUID


class IBillingReportService(Protocol):
    async def get_active_shift_id(self) -> UUID | None:
        """Lấy mã ca làm việc đang mở hiện tại."""
        ...
