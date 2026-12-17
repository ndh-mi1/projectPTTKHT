"""Cổng dữ liệu M4. Adapter PostgreSQL cần cùng một transaction cho mọi ghi.

Không gọi API M1/M2 rời rạc khi commit: hóa đơn + đóng đơn + trả bàn phải
thành công cùng nhau. Hợp đồng khóa ngoại M2 hiện chưa được nhóm cung cấp.
"""

from abc import ABC, abstractmethod
from contextlib import contextmanager
from copy import deepcopy
from threading import RLock
from typing import ContextManager, Iterator
from uuid import UUID

from .models import Invoice, OrderStatus, ServiceOrder, Shift


class BillingRepository(ABC):
    @abstractmethod
    def transaction(self) -> ContextManager[None]: ...

    @abstractmethod
    def orders(self) -> list[ServiceOrder]: ...

    @abstractmethod
    def order(self, ma_don: UUID) -> ServiceOrder | None: ...

    @abstractmethod
    def save_order(self, order: ServiceOrder) -> None: ...

    @abstractmethod
    def invoices(self) -> list[Invoice]: ...

    @abstractmethod
    def invoice(self, ma_hoa_don: UUID) -> Invoice | None: ...

    @abstractmethod
    def add_invoice(self, invoice: Invoice) -> None: ...

    @abstractmethod
    def shifts(self) -> list[Shift]: ...

    @abstractmethod
    def shift(self, ma_ca: UUID) -> Shift | None: ...

    @abstractmethod
    def save_shift(self, shift: Shift) -> None: ...

    @abstractmethod
    def release_table(self, ma_ban: UUID) -> None: ...


class MockBillingRepository(BillingRepository):
    """Bộ nhớ riêng M4, khóa đồng thời và rollback; chỉ chạy một worker demo."""

    def __init__(self, orders: list[ServiceOrder], invoices: list[Invoice], shifts: list[Shift]):
        self._orders = {o.ma_don: o.model_copy(deep=True) for o in orders}
        self._invoices = {i.ma_hoa_don: i.model_copy(deep=True) for i in invoices}
        self._shifts = {s.ma_ca: s.model_copy(deep=True) for s in shifts}
        self._tables = {o.ma_ban: "CHO_THANH_TOAN" if o.trang_thai == OrderStatus.CHO_THANH_TOAN else "TRONG" for o in orders}
        self._lock = RLock()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._lock:
            snapshot = deepcopy((self._orders, self._invoices, self._shifts, self._tables))
            try:
                yield
            except Exception:
                self._orders, self._invoices, self._shifts, self._tables = snapshot
                raise

    def orders(self):
        with self._lock:
            return [o.model_copy(deep=True) for o in self._orders.values()]

    def order(self, ma_don):
        with self._lock:
            value = self._orders.get(ma_don)
            return value.model_copy(deep=True) if value else None

    def save_order(self, order):
        with self._lock:
            self._orders[order.ma_don] = order.model_copy(deep=True)

    def invoices(self):
        with self._lock:
            return [i.model_copy(deep=True) for i in self._invoices.values()]

    def invoice(self, ma_hoa_don):
        with self._lock:
            value = self._invoices.get(ma_hoa_don)
            return value.model_copy(deep=True) if value else None

    def add_invoice(self, invoice):
        with self._lock:
            if any(i.ma_don == invoice.ma_don or i.so_hoa_don == invoice.so_hoa_don or i.ma_hoa_don == invoice.ma_hoa_don for i in self._invoices.values()):
                raise ValueError("Đơn đã có hóa đơn hoặc mã hóa đơn bị trùng")
            self._invoices[invoice.ma_hoa_don] = invoice.model_copy(deep=True)

    def shifts(self):
        with self._lock:
            return [s.model_copy(deep=True) for s in self._shifts.values()]

    def shift(self, ma_ca):
        with self._lock:
            value = self._shifts.get(ma_ca)
            return value.model_copy(deep=True) if value else None

    def save_shift(self, shift):
        with self._lock:
            self._shifts[shift.ma_ca] = shift.model_copy(deep=True)

    def release_table(self, ma_ban):
        with self._lock:
            self._tables[ma_ban] = "TRONG"

    def table_status(self, ma_ban: UUID) -> str | None:
        with self._lock:
            return self._tables.get(ma_ban)
