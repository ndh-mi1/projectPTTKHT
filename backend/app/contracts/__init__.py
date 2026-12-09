"""Hợp đồng giao tiếp (Interfaces / Protocols) giữa 4 Module M1..M4."""

from app.contracts.billing_report import IBillingReportService
from app.contracts.menu_kds import IMenuKdsService
from app.contracts.orders import IOrderService
from app.contracts.table_auth import ITableAuthService

__all__ = [
    "ITableAuthService",
    "IOrderService",
    "IMenuKdsService",
    "IBillingReportService",
]
