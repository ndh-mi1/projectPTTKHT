"""Interface hợp đồng của Module 1 (Khu vực, Bàn, Đặt bàn & Auth)."""

from typing import Protocol
from uuid import UUID


class ITableAuthService(Protocol):
    async def verify_tables_available(self, table_ids: list[UUID]) -> bool:
        """Kiểm tra danh sách bàn có sẵn sàng để mở/gộp không."""
        ...

    async def set_table_status(self, table_ids: list[UUID], status: str) -> None:
        """Cập nhật trạng thái nhiều bàn qua hợp đồng M1."""
        ...
