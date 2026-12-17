"use client";

import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  ArrowRightLeft,
  Beer,
  CheckCircle2,
  Flame,
  GitMerge,
  History,
  Minus,
  Plus,
  Receipt,
  RefreshCw,
  Scissors,
  Search,
  Send,
  ShieldAlert,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import { useStoredUser } from "@/lib/auth";
import { fetchTables, type TableItem } from "@/lib/m1Api";
import {
  addOrderRound,
  cancelOrderItem,
  fetchMenuCatalog,
  fetchOrderHistory,
  fetchOrders,
  mergeTablesOrOrders,
  openOrder,
  requestCheckout,
  splitTableOrOrder,
  transferTable,
  updateOrderItem,
  type KdsStatus,
  type MenuCatalogItem,
  type OrderDetail,
  type OrderLineItem,
  type OrderStatus,
  type StationType,
  type TableEventType,
  type TableHistoryItem,
} from "@/lib/m2Api";
import { getSupabaseClient } from "@/lib/supabase";

type ActiveTab = "ORDER" | "ROUNDS" | "TABLES" | "HISTORY";

type CartDraftItem = {
  ma_mon: string;
  ten_mon: string;
  don_vi_tinh: string;
  don_gia: number;
  tram_che_bien: StationType;
  so_luong: number;
  ghi_chu: string;
};

const ORDER_STATUS_META: Record<OrderStatus, { label: string; cls: string }> = {
  DANG_MO: { label: "Đang phục vụ", cls: "border-[#d92b21]/30 bg-[#fef3f2] text-[#d92b21]" },
  CHO_THANH_TOAN: { label: "Chờ thanh toán", cls: "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]" },
  DA_THANH_TOAN: { label: "Đã thanh toán", cls: "border-black/20 bg-[#f2f2f2] text-[#0a0a0a]" },
  DA_HUY: { label: "Đã hủy / gộp", cls: "border-black/15 bg-[#f2f2f2] text-[#595959]" },
};

const KDS_STATUS_META: Record<KdsStatus, { label: string; cls: string }> = {
  CHO_CHE_BIEN: { label: "Chờ chế biến", cls: "border-[#9a5200]/30 bg-[#fff8eb] text-[#9a5200]" },
  DANG_LAM: { label: "Đang làm", cls: "border-[#d92b21]/30 bg-[#fef3f2] text-[#d92b21]" },
  DA_RA_MON: { label: "Đã ra bàn", cls: "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]" },
  DA_HUY: { label: "Đã hủy", cls: "border-black/20 bg-[#f2f2f2] text-[#595959] line-through" },
  HET_MON: { label: "Hết món", cls: "border-black/20 bg-[#f2f2f2] text-[#595959]" },
};

const EVENT_LABELS: Record<TableEventType, string> = {
  MO_BAN: "Mở bàn",
  CHUYEN_BAN: "Chuyển bàn",
  GOP_BAN: "Gộp bàn / đơn",
  TACH_BAN: "Tách bàn",
  TACH_DON: "Tách đơn tại chỗ",
  YEU_CAU_THANH_TOAN: "Báo thanh toán",
  DONG_DON: "Đóng đơn",
};

function formatVnd(amount: number): string {
  return `${amount.toLocaleString("vi-VN")}đ`;
}

function formatTime(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
}

export default function ServicePage() {
  const user = useStoredUser();
  const [orders, setOrders] = useState<OrderDetail[]>([]);
  const [tables, setTables] = useState<TableItem[]>([]);
  const [menu, setMenu] = useState<MenuCatalogItem[]>([]);
  const [selectedOrderId, setSelectedOrderId] = useState<string>("");
  const [history, setHistory] = useState<TableHistoryItem[]>([]);
  const [activeTab, setActiveTab] = useState<ActiveTab>("ORDER");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [realtimeLive, setRealtimeLive] = useState(false);

  // Mở bàn mới (2.1)
  const [showOpenModal, setShowOpenModal] = useState(false);
  const [openSelectedBanIds, setOpenSelectedBanIds] = useState<string[]>([]);
  const [openGuests, setOpenGuests] = useState("4");
  const [openNote, setOpenNote] = useState("");

  // Gọi món nhiều đợt (2.2)
  const [stationFilter, setStationFilter] = useState<"ALL" | StationType>("ALL");
  const [menuQuery, setMenuQuery] = useState("");
  const [cart, setCart] = useState<CartDraftItem[]>([]);

  // Hủy món có kiểm soát — Inline Manager Override (2.3)
  const [cancelTarget, setCancelTarget] = useState<OrderLineItem | null>(null);
  const [cancelReason, setCancelReason] = useState("");
  const [mgrUsername, setMgrUsername] = useState("");
  const [mgrPassword, setMgrPassword] = useState("");

  // Chuyển / Gộp / Tách bàn (2.4)
  const [transferSrcBan, setTransferSrcBan] = useState("");
  const [transferDstBan, setTransferDstBan] = useState("");
  const [transferNote, setTransferNote] = useState("");

  const [mergeExtraBanIds, setMergeExtraBanIds] = useState<string[]>([]);
  const [mergeSourceOrderId, setMergeSourceOrderId] = useState("");

  const [splitMode, setSplitMode] = useState<"TACH_DON_TAI_CHO" | "TACH_BAN">("TACH_DON_TAI_CHO");
  const [splitDstBan, setSplitDstBan] = useState("");
  const [splitGuests, setSplitGuests] = useState("2");
  const [splitSelection, setSplitSelection] = useState<Record<string, number>>({});

  const loadAll = useCallback(async () => {
    try {
      const [orderData, tableData, menuData] = await Promise.all([
        fetchOrders(),
        fetchTables(),
        fetchMenuCatalog(),
      ]);
      setError(null);
      setOrders(orderData);
      setTables(tableData);
      setMenu(menuData);
      setSelectedOrderId((prev) => {
        if (prev && orderData.some((o) => o.ma_don === prev)) return prev;
        return orderData[0]?.ma_don ?? "";
      });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError("Phiên đăng nhập chưa được thiết lập hoặc đã hết hạn. Vui lòng đăng nhập lại.");
      } else {
        setError(err instanceof Error ? err.message : "Không thể tải dữ liệu phục vụ bàn.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const selectedOrder = useMemo(
    () => orders.find((o) => o.ma_don === selectedOrderId) ?? null,
    [orders, selectedOrderId]
  );

  // Tải lịch sử khi đổi đơn chọn hoặc mở tab History
  useEffect(() => {
    if (!selectedOrderId) {
      setHistory([]);
      return;
    }
    let cancelled = false;
    fetchOrderHistory(selectedOrderId)
      .then((rows) => {
        if (!cancelled) setHistory(rows);
      })
      .catch(() => {
        if (!cancelled) setHistory([]);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedOrderId, orders]);

  // Đồng bộ bàn nguồn mặc định cho form chuyển bàn
  useEffect(() => {
    if (selectedOrder && selectedOrder.danh_sach_ban.length > 0) {
      setTransferSrcBan(selectedOrder.danh_sach_ban[0].ma_ban);
    } else {
      setTransferSrcBan("");
    }
    setSplitSelection({});
  }, [selectedOrder]);

  // Đăng ký Supabase Realtime nếu cấu hình đủ NEXT_PUBLIC_SUPABASE_*
  useEffect(() => {
    const supabase = getSupabaseClient();
    if (!supabase) return;
    const channel = supabase
      .channel("m2-orders-service-updates")
      .on("postgres_changes", { event: "*", schema: "public", table: "don_phuc_vu" }, () => void loadAll())
      .on("postgres_changes", { event: "*", schema: "public", table: "chi_tiet_order" }, () => void loadAll())
      .on("postgres_changes", { event: "*", schema: "public", table: "mon_an" }, () => void loadAll())
      .subscribe((st) => setRealtimeLive(st === "SUBSCRIBED"));
    return () => {
      void supabase.removeChannel(channel);
    };
  }, [loadAll]);

  const availableTablesToOpen = useMemo(
    () => tables.filter((t) => t.trang_thai === "TRONG" || t.trang_thai === "DA_DAT"),
    [tables]
  );
  const emptyTables = useMemo(() => tables.filter((t) => t.trang_thai === "TRONG"), [tables]);
  const otherOpenOrders = useMemo(
    () => orders.filter((o) => o.ma_don !== selectedOrderId && o.trang_thai === "DANG_MO"),
    [orders, selectedOrderId]
  );

  const filteredMenu = useMemo(() => {
    const q = menuQuery.trim().toLowerCase();
    return menu.filter((m) => {
      if (stationFilter !== "ALL" && m.tram_che_bien !== stationFilter) return false;
      if (q && !m.ten_mon.toLowerCase().includes(q) && !m.ma_mon_code.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [menu, stationFilter, menuQuery]);

  const cartTotal = useMemo(
    () => cart.reduce((acc, c) => acc + c.so_luong * c.don_gia, 0),
    [cart]
  );

  const canServe = !user || user.vai_tro === "PHUC_VU" || user.vai_tro === "QUAN_LY";

  // --- Handlers: 2.1 Mở bàn ---
  async function handleOpenOrder(e: FormEvent) {
    e.preventDefault();
    if (openSelectedBanIds.length === 0) {
      setError("Vui lòng chọn ít nhất 1 bàn trống hoặc đã đặt để mở đơn.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const created = await openOrder({
        ma_ban_ids: openSelectedBanIds,
        so_khach: Number(openGuests) || 2,
        ghi_chu: openNote.trim() || undefined,
      });
      setShowOpenModal(false);
      setOpenSelectedBanIds([]);
      setOpenNote("");
      setSelectedOrderId(created.ma_don);
      setActiveTab("ORDER");
      setNotice(`Đã mở đơn ${created.ma_don_code} cho bàn ${created.danh_sach_ban.map((b) => b.so_ban).join(" + ")}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể mở bàn mới.");
    } finally {
      setBusy(false);
    }
  }

  // --- Handlers: 2.2 Gọi món nhiều đợt ---
  function addToCart(item: MenuCatalogItem) {
    if (!item.con_mon || (item.so_luong_con_lai !== null && item.so_luong_con_lai <= 0)) return;
    setCart((prev) => {
      const existing = prev.find((x) => x.ma_mon === item.ma_mon);
      if (existing) {
        return prev.map((x) => (x.ma_mon === item.ma_mon ? { ...x, so_luong: x.so_luong + 1 } : x));
      }
      return [
        ...prev,
        {
          ma_mon: item.ma_mon,
          ten_mon: item.ten_mon,
          don_vi_tinh: item.don_vi_tinh,
          don_gia: item.don_gia,
          tram_che_bien: item.tram_che_bien,
          so_luong: 1,
          ghi_chu: "",
        },
      ];
    });
  }

  function updateCartQty(ma_mon: string, delta: number) {
    setCart((prev) =>
      prev
        .map((x) => (x.ma_mon === ma_mon ? { ...x, so_luong: x.so_luong + delta } : x))
        .filter((x) => x.so_luong > 0)
    );
  }

  async function handleSendRound() {
    if (!selectedOrder || cart.length === 0) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await addOrderRound(
        selectedOrder.ma_don,
        cart.map((c) => ({
          ma_mon: c.ma_mon,
          so_luong: c.so_luong,
          ghi_chu: c.ghi_chu.trim() || undefined,
        }))
      );
      setCart([]);
      setNotice(
        `Đã gửi Đợt ${updated.dot_hien_tai} (${updated.ma_don_code}) — hệ thống tự tách phiếu sang Quầy bia & Bếp nóng.`
      );
      setActiveTab("ROUNDS");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể gửi đợt gọi món.");
    } finally {
      setBusy(false);
    }
  }

  // --- Handlers: 2.3 Sửa & Hủy món có kiểm soát ---
  async function handleQuickAdjustQty(item: OrderLineItem, delta: number) {
    if (!selectedOrder) return;
    const nextQty = item.so_luong + delta;
    if (nextQty <= 0) {
      setCancelTarget(item);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await updateOrderItem(selectedOrder.ma_don, item.ma_chi_tiet, {
        so_luong: nextQty,
        ghi_chu: item.ghi_chu ?? undefined,
      });
      setNotice(`Đã cập nhật ${item.ten_mon} → ${nextQty} ${item.don_vi_tinh}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể sửa số lượng món.");
    } finally {
      setBusy(false);
    }
  }

  async function handleConfirmCancel(e: FormEvent) {
    e.preventDefault();
    if (!selectedOrder || !cancelTarget) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const needsOverride =
        (cancelTarget.trang_thai === "DANG_LAM" || cancelTarget.trang_thai === "DA_RA_MON") &&
        user?.vai_tro !== "QUAN_LY";
      await cancelOrderItem(selectedOrder.ma_don, cancelTarget.ma_chi_tiet, {
        ly_do_huy: cancelReason.trim(),
        quan_ly_ten_dang_nhap: needsOverride ? mgrUsername.trim() : undefined,
        quan_ly_mat_khau: needsOverride ? mgrPassword : undefined,
      });
      setNotice(`Đã hủy món '${cancelTarget.ten_mon}' và lưu vết kiểm soát.`);
      setCancelTarget(null);
      setCancelReason("");
      setMgrUsername("");
      setMgrPassword("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể hủy món.");
    } finally {
      setBusy(false);
    }
  }

  // --- Handlers: 2.4 Chuyển / Gộp / Tách ---
  async function handleTransfer(e: FormEvent) {
    e.preventDefault();
    if (!selectedOrder || !transferSrcBan || !transferDstBan) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await transferTable(selectedOrder.ma_don, {
        ma_ban_nguon: transferSrcBan,
        ma_ban_dich: transferDstBan,
        ghi_chu: transferNote.trim() || undefined,
      });
      setTransferDstBan("");
      setTransferNote("");
      setNotice("Đã chuyển bàn và cập nhật trạng thái trên sơ đồ bàn.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể chuyển bàn.");
    } finally {
      setBusy(false);
    }
  }

  async function handleMerge(e: FormEvent) {
    e.preventDefault();
    if (!selectedOrder) return;
    if (mergeExtraBanIds.length === 0 && !mergeSourceOrderId) {
      setError("Chọn ít nhất 1 bàn trống ghép thêm hoặc 1 đơn đang mở để gộp.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await mergeTablesOrOrders(selectedOrder.ma_don, {
        ma_ban_them_ids: mergeExtraBanIds,
        ma_don_bi_gop: mergeSourceOrderId || undefined,
      });
      setMergeExtraBanIds([]);
      setMergeSourceOrderId("");
      setNotice("Đã gộp bàn/đơn thành công và ghi lịch sử biến động.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể gộp bàn/đơn.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSplit(e: FormEvent) {
    e.preventDefault();
    if (!selectedOrder) return;
    const items = Object.entries(splitSelection)
      .filter(([, qty]) => qty > 0)
      .map(([ma_chi_tiet, so_luong_tach]) => ({ ma_chi_tiet, so_luong_tach }));
    if (items.length === 0) {
      setError("Vui lòng chọn ít nhất 1 món cần tách sang đơn mới.");
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await splitTableOrOrder(selectedOrder.ma_don, {
        kieu_tach: splitMode,
        ma_ban_dich: splitMode === "TACH_BAN" ? splitDstBan || undefined : undefined,
        so_khach_moi: Number(splitGuests) || 1,
        items,
      });
      setSplitSelection({});
      setSplitDstBan("");
      setNotice(
        `Đã tách thành công đơn mới ${res.don_moi.ma_don_code} (${ORDER_STATUS_META[res.don_moi.trang_thai].label}).`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tách bàn/đơn.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRequestCheckout() {
    if (!selectedOrder) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await requestCheckout(selectedOrder.ma_don);
      setNotice(`Đơn ${selectedOrder.ma_don_code} đã chuyển Chờ thanh toán cho Thu ngân (M4).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể báo thanh toán.");
    } finally {
      setBusy(false);
    }
  }

  const splittableItems = useMemo(() => {
    if (!selectedOrder) return [];
    return selectedOrder.cac_dot_goi
      .flatMap((r) => r.items)
      .filter((it) => it.trang_thai !== "DA_HUY" && it.trang_thai !== "HET_MON");
  }, [selectedOrder]);

  return (
    <div className="enter-once space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-black/12 pb-5 sm:flex-row sm:items-end">
        <div>
          <p className="font-mono text-[13px] text-[#595959]">
            Module 2 · Gói B · Mở bàn, Gọi món nhiều đợt, Hủy món &amp; Chuyển/Gộp/Tách
          </p>
          <h1 className="mt-1 text-3xl font-medium tracking-[-0.03em]">
            Phục vụ tại bàn &amp; Gọi món
          </h1>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="inline-flex h-11 items-center gap-2 rounded-lg border border-black/15 bg-[#f2f2f2] px-3 font-mono text-[12px] text-[#0a0a0a]">
            <span
              className={`h-2 w-2 rounded-full ${realtimeLive ? "bg-[#136f3a]" : "bg-[#595959]"}`}
              aria-hidden="true"
            />
            {realtimeLive ? "Realtime đã kết nối" : "Đồng bộ REST API"}
          </span>
          <button
            type="button"
            onClick={() => void loadAll()}
            className="inline-flex h-11 items-center gap-2 rounded-lg border border-black/24 bg-white px-4 text-sm font-medium hover:bg-[#f2f2f2]"
          >
            <RefreshCw className="h-4 w-4" />
            Làm mới
          </button>
          {canServe && (
            <button
              type="button"
              onClick={() => setShowOpenModal(true)}
              className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219]"
            >
              <Plus className="h-4 w-4" />
              Mở bàn mới
            </button>
          )}
        </div>
      </div>

      {/* KPI tóm tắt nhanh */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-lg border border-black/12 bg-[#f2f2f2] p-4">
          <p className="font-mono text-[12px] text-[#595959]">Đơn đang hoạt động</p>
          <p className="mt-1 text-2xl font-semibold text-[#0a0a0a]">{orders.length}</p>
        </div>
        <div className="rounded-lg border border-black/12 bg-[#f2f2f2] p-4">
          <p className="font-mono text-[12px] text-[#595959]">Bàn trống sẵn sàng</p>
          <p className="mt-1 text-2xl font-semibold text-[#136f3a]">{emptyTables.length}</p>
        </div>
        <div className="rounded-lg border border-black/12 bg-[#f2f2f2] p-4">
          <p className="font-mono text-[12px] text-[#595959]">Món Quầy bia (đang mở)</p>
          <p className="mt-1 text-2xl font-semibold text-[#0a0a0a]">
            {orders.reduce((s, o) => s + o.so_mon_quay_bia, 0)}
          </p>
        </div>
        <div className="rounded-lg border border-black/12 bg-[#f2f2f2] p-4">
          <p className="font-mono text-[12px] text-[#595959]">Tổng tạm tính hiện tại</p>
          <p className="mt-1 font-mono text-xl font-semibold text-[#d92b21]">
            {formatVnd(orders.reduce((s, o) => s + o.tong_tien_tam_tinh, 0))}
          </p>
        </div>
      </div>

      {/* Alerts */}
      {error && (
        <div className="flex items-start justify-between gap-3 rounded-lg border border-[#d92b21]/40 bg-[#fef3f2] px-4 py-3 text-sm text-[#d92b21]">
          <span>{error}</span>
          <button type="button" onClick={() => setError(null)} aria-label="Đóng thông báo lỗi">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}
      {notice && (
        <div className="flex items-start justify-between gap-3 rounded-lg border border-[#136f3a]/30 bg-[#eef8f2] px-4 py-3 text-sm text-[#136f3a]">
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            {notice}
          </span>
          <button type="button" onClick={() => setNotice(null)} aria-label="Đóng thông báo">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Main Split Workspace */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Cột trái: Danh sách đơn đang mở / chờ thanh toán */}
        <section className="space-y-3 lg:col-span-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#0a0a0a]">Danh sách đơn tại bàn</h2>
            <span className="font-mono text-xs text-[#595959]">{orders.length} đơn</span>
          </div>

          {loading ? (
            <div className="rounded-lg border border-black/12 p-6 text-sm text-[#595959]">
              Đang tải dữ liệu đơn phục vụ...
            </div>
          ) : orders.length === 0 ? (
            <div className="rounded-lg border border-dashed border-black/20 p-6 text-center text-sm text-[#595959]">
              Chưa có bàn nào đang phục vụ. Bấm <strong>Mở bàn mới</strong> để tiếp nhận khách.
            </div>
          ) : (
            <div className="space-y-2.5">
              {orders.map((ord) => {
                const active = ord.ma_don === selectedOrderId;
                const meta = ORDER_STATUS_META[ord.trang_thai];
                const tableLabel =
                  ord.danh_sach_ban.length > 0
                    ? ord.danh_sach_ban.map((b) => b.so_ban).join(" + ")
                    : "Đơn tách tại chỗ";
                return (
                  <button
                    key={ord.ma_don}
                    type="button"
                    onClick={() => setSelectedOrderId(ord.ma_don)}
                    className={`w-full rounded-lg border p-4 text-left transition-colors ${
                      active
                        ? "border-[#0a0a0a] bg-[#f2f2f2] ring-1 ring-[#0a0a0a]"
                        : "border-black/12 bg-white hover:bg-[#f2f2f2]/60"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-base font-semibold text-[#0a0a0a]">{tableLabel}</p>
                        <p className="font-mono text-[12px] text-[#595959]">
                          {ord.ma_don_code} · Mở lúc {formatTime(ord.thoi_gian_mo)}
                        </p>
                      </div>
                      <span className={`rounded border px-2 py-0.5 font-mono text-[11px] ${meta.cls}`}>
                        {meta.label}
                      </span>
                    </div>

                    <div className="mt-3 flex items-center justify-between text-xs text-[#595959]">
                      <span className="inline-flex items-center gap-1">
                        <Users className="h-3.5 w-3.5" />
                        {ord.so_khach} khách · {ord.dot_hien_tai} đợt
                      </span>
                      <span className="font-mono text-sm font-semibold text-[#0a0a0a]">
                        {formatVnd(ord.tong_tien_tam_tinh)}
                      </span>
                    </div>

                    {ord.don_goc_id && (
                      <p className="mt-2 font-mono text-[11px] text-[#136f3a]">
                        ↳ Đơn con tách ra (tuân thủ QT1)
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </section>

        {/* Cột phải: Chi tiết & Thao tác trên đơn đang chọn */}
        <section className="lg:col-span-8">
          {!selectedOrder ? (
            <div className="rounded-lg border border-black/12 bg-[#f2f2f2]/40 p-10 text-center text-sm text-[#595959]">
              Chọn một đơn phục vụ ở cột bên trái hoặc mở bàn mới để bắt đầu gọi món.
            </div>
          ) : (
            <div className="rounded-lg border border-black/15 bg-white">
              {/* Order Top Bar */}
              <div className="flex flex-col justify-between gap-3 border-b border-black/12 p-5 sm:flex-row sm:items-center">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-xl font-semibold text-[#0a0a0a]">
                      {selectedOrder.danh_sach_ban.length > 0
                        ? `Bàn ${selectedOrder.danh_sach_ban.map((b) => b.so_ban).join(" + ")}`
                        : "Đơn tách thanh toán tại chỗ"}
                    </h2>
                    <span
                      className={`rounded border px-2 py-0.5 font-mono text-[11px] ${
                        ORDER_STATUS_META[selectedOrder.trang_thai].cls
                      }`}
                    >
                      {ORDER_STATUS_META[selectedOrder.trang_thai].label}
                    </span>
                  </div>
                  <p className="mt-1 font-mono text-xs text-[#595959]">
                    {selectedOrder.ma_don_code} · {selectedOrder.so_khach} khách · Đợt hiện tại:{" "}
                    {selectedOrder.dot_hien_tai} · Quầy bia: {selectedOrder.so_mon_quay_bia} · Bếp nóng:{" "}
                    {selectedOrder.so_mon_bep_nong}
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <p className="font-mono text-[11px] text-[#595959]">Tạm tính</p>
                    <p className="font-mono text-lg font-semibold text-[#d92b21]">
                      {formatVnd(selectedOrder.tong_tien_tam_tinh)}
                    </p>
                  </div>
                  {selectedOrder.trang_thai === "DANG_MO" && (
                    <button
                      type="button"
                      disabled={busy || selectedOrder.tong_so_mon_hop_le === 0}
                      onClick={() => void handleRequestCheckout()}
                      className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#0a0a0a] px-4 text-sm font-medium text-white hover:bg-[#262626] disabled:opacity-40"
                    >
                      <Receipt className="h-4 w-4" />
                      Báo Thu ngân
                    </button>
                  )}
                </div>
              </div>

              {/* Navigation Tabs */}
              <div className="flex flex-wrap border-b border-black/12 bg-[#f2f2f2]/60 px-3 pt-2">
                {(
                  [
                    { id: "ORDER", label: `2.2 Gọi đợt ${selectedOrder.dot_hien_tai + 1}`, icon: Plus },
                    { id: "ROUNDS", label: `2.3 Các đợt & Hủy món (${selectedOrder.dot_hien_tai})`, icon: ShieldAlert },
                    { id: "TABLES", label: "2.4 Chuyển / Gộp / Tách", icon: ArrowRightLeft },
                    { id: "HISTORY", label: `Lịch sử (${history.length})`, icon: History },
                  ] as const
                ).map((t) => {
                  const Icon = t.icon;
                  const isAct = activeTab === t.id;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => setActiveTab(t.id)}
                      className={`inline-flex min-h-[44px] items-center gap-2 border-b-2 px-4 text-sm font-medium transition-colors ${
                        isAct
                          ? "border-[#d92b21] bg-white text-[#0a0a0a]"
                          : "border-transparent text-[#595959] hover:text-[#0a0a0a]"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      {t.label}
                    </button>
                  );
                })}
              </div>

              {/* TAB 1: GỌI MÓN THEO ĐỢT (2.2) */}
              {activeTab === "ORDER" && (
                <div className="space-y-5 p-5">
                  {selectedOrder.trang_thai !== "DANG_MO" ? (
                    <div className="rounded-lg border border-[#9a5200]/30 bg-[#fff8eb] p-4 text-sm text-[#9a5200]">
                      Đơn đang ở trạng thái <strong>{ORDER_STATUS_META[selectedOrder.trang_thai].label}</strong> — không thể gửi thêm đợt gọi món mới.
                    </div>
                  ) : (
                    <>
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                        <div className="flex items-center gap-1.5">
                          {(
                            [
                              { id: "ALL", label: "Tất cả" },
                              { id: "QUAY_BIA", label: "Quầy bia" },
                              { id: "BEP_NONG", label: "Bếp nóng" },
                            ] as const
                          ).map((f) => (
                            <button
                              key={f.id}
                              type="button"
                              onClick={() => setStationFilter(f.id)}
                              className={`h-9 rounded-lg border px-3 text-xs font-medium ${
                                stationFilter === f.id
                                  ? "border-[#0a0a0a] bg-[#0a0a0a] text-white"
                                  : "border-black/15 bg-white text-[#595959] hover:bg-[#f2f2f2]"
                              }`}
                            >
                              {f.label}
                            </button>
                          ))}
                        </div>
                        <div className="relative">
                          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#595959]" />
                          <input
                            type="text"
                            value={menuQuery}
                            onChange={(e) => setMenuQuery(e.target.value)}
                            placeholder="Tìm bia, món nhắm..."
                            className="h-9 w-full rounded-lg border border-black/20 pl-9 pr-3 text-sm sm:w-64"
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                        {filteredMenu.map((item) => {
                          const outOfStock =
                            !item.con_mon || (item.so_luong_con_lai !== null && item.so_luong_con_lai <= 0);
                          return (
                            <button
                              key={item.ma_mon}
                              type="button"
                              disabled={outOfStock || !canServe}
                              onClick={() => addToCart(item)}
                              className={`flex items-start justify-between gap-2 rounded-lg border p-3 text-left transition-colors ${
                                outOfStock
                                  ? "cursor-not-allowed border-black/10 bg-[#f2f2f2] opacity-55"
                                  : "border-black/15 bg-white hover:border-[#0a0a0a] hover:bg-[#f2f2f2]/50"
                              }`}
                            >
                              <div className="min-w-0">
                                <div className="flex items-center gap-1.5">
                                  {item.tram_che_bien === "QUAY_BIA" ? (
                                    <Beer className="h-3.5 w-3.5 shrink-0 text-[#9a5200]" />
                                  ) : (
                                    <Flame className="h-3.5 w-3.5 shrink-0 text-[#d92b21]" />
                                  )}
                                  <p className="truncate text-sm font-medium text-[#0a0a0a]">{item.ten_mon}</p>
                                </div>
                                <p className="mt-0.5 font-mono text-[11px] text-[#595959]">
                                  {item.ma_mon_code} · {item.don_vi_tinh}
                                  {item.so_luong_con_lai !== null ? ` · Còn ${item.so_luong_con_lai}` : ""}
                                </p>
                              </div>
                              <div className="shrink-0 text-right">
                                <p className="font-mono text-sm font-semibold text-[#0a0a0a]">
                                  {formatVnd(item.don_gia)}
                                </p>
                                {outOfStock ? (
                                  <span className="font-mono text-[10px] text-[#d92b21]">HẾT MÓN (QT2)</span>
                                ) : (
                                  <span className="font-mono text-[10px] text-[#136f3a]">+ Chọn</span>
                                )}
                              </div>
                            </button>
                          );
                        })}
                      </div>

                      {/* Giỏ đợt mới */}
                      <div className="rounded-lg border border-black/20 bg-[#f2f2f2]/70 p-4">
                        <div className="flex items-center justify-between">
                          <h3 className="text-sm font-semibold text-[#0a0a0a]">
                            Phiếu dự kiến Đợt {selectedOrder.dot_hien_tai + 1} ({cart.length} món)
                          </h3>
                          <span className="font-mono text-sm font-semibold text-[#d92b21]">
                            {formatVnd(cartTotal)}
                          </span>
                        </div>

                        {cart.length === 0 ? (
                          <p className="mt-2 text-xs text-[#595959]">
                            Chạm vào các món phía trên để thêm vào đợt gọi mới. Đơn giá sẽ được cố định tại thời điểm gửi (QT3).
                          </p>
                        ) : (
                          <div className="mt-3 space-y-2.5">
                            {cart.map((c) => (
                              <div
                                key={c.ma_mon}
                                className="flex flex-col gap-2 rounded-lg border border-black/12 bg-white p-3 sm:flex-row sm:items-center sm:justify-between"
                              >
                                <div className="min-w-0 flex-1">
                                  <p className="text-sm font-medium text-[#0a0a0a]">
                                    {c.ten_mon}{" "}
                                    <span className="font-mono text-xs text-[#595959]">
                                      ({c.tram_che_bien === "QUAY_BIA" ? "Quầy bia" : "Bếp nóng"})
                                    </span>
                                  </p>
                                  <input
                                    type="text"
                                    value={c.ghi_chu}
                                    onChange={(e) =>
                                      setCart((prev) =>
                                        prev.map((x) =>
                                          x.ma_mon === c.ma_mon ? { ...x, ghi_chu: e.target.value } : x
                                        )
                                      )
                                    }
                                    placeholder="Ghi chú bếp/quầy (vd: ít cay, không hành, rót ít bọt)..."
                                    className="mt-1.5 h-8 w-full rounded border border-black/15 px-2.5 text-xs"
                                  />
                                </div>
                                <div className="flex items-center gap-2">
                                  <button
                                    type="button"
                                    onClick={() => updateCartQty(c.ma_mon, -1)}
                                    className="flex h-8 w-8 items-center justify-center rounded border border-black/20 bg-white hover:bg-[#f2f2f2]"
                                  >
                                    <Minus className="h-3.5 w-3.5" />
                                  </button>
                                  <span className="w-7 text-center font-mono text-sm font-semibold">
                                    {c.so_luong}
                                  </span>
                                  <button
                                    type="button"
                                    onClick={() => updateCartQty(c.ma_mon, 1)}
                                    className="flex h-8 w-8 items-center justify-center rounded border border-black/20 bg-white hover:bg-[#f2f2f2]"
                                  >
                                    <Plus className="h-3.5 w-3.5" />
                                  </button>
                                  <span className="w-20 text-right font-mono text-xs font-medium">
                                    {formatVnd(c.so_luong * c.don_gia)}
                                  </span>
                                </div>
                              </div>
                            ))}

                            <div className="flex justify-end pt-2">
                              <button
                                type="button"
                                disabled={busy || cart.length === 0}
                                onClick={() => void handleSendRound()}
                                className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#d92b21] px-5 text-sm font-medium text-white hover:bg-[#b82219] disabled:opacity-40"
                              >
                                <Send className="h-4 w-4" />
                                Gửi Đợt {selectedOrder.dot_hien_tai + 1} xuống Quầy bia &amp; Bếp
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    </>
                  )}
                </div>
              )}

              {/* TAB 2: CÁC ĐỢT ĐÃ GỌI & HỦY MÓN CÓ KIỂM SOÁT (2.2 + 2.3) */}
              {activeTab === "ROUNDS" && (
                <div className="space-y-4 p-5">
                  {selectedOrder.cac_dot_goi.length === 0 ? (
                    <p className="text-sm text-[#595959]">Đơn mới mở, chưa có đợt gọi món nào.</p>
                  ) : (
                    selectedOrder.cac_dot_goi.map((round) => (
                      <div key={round.dot_goi} className="rounded-lg border border-black/15">
                        <div className="flex items-center justify-between border-b border-black/10 bg-[#f2f2f2] px-4 py-2.5">
                          <span className="font-mono text-xs font-semibold text-[#0a0a0a]">
                            ĐỢT {round.dot_goi} · Gọi lúc {formatTime(round.thoi_gian_goi)}
                          </span>
                          <span className="font-mono text-xs font-semibold text-[#0a0a0a]">
                            {round.so_luong_mon_hop_le} phần · {formatVnd(round.tong_tien_dot)}
                          </span>
                        </div>
                        <div className="divide-y divide-black/10">
                          {round.items.map((item) => {
                            const kdsMeta = KDS_STATUS_META[item.trang_thai];
                            const canModify = canServe && item.trang_thai === "CHO_CHE_BIEN";
                            const canCancel =
                              canServe &&
                              item.trang_thai !== "DA_HUY" &&
                              item.trang_thai !== "HET_MON";
                            const requiresManager =
                              item.trang_thai === "DANG_LAM" || item.trang_thai === "DA_RA_MON";
                            return (
                              <div
                                key={item.ma_chi_tiet}
                                className="flex flex-col justify-between gap-2 p-3.5 sm:flex-row sm:items-center"
                              >
                                <div className="min-w-0 flex-1">
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span className="text-sm font-medium text-[#0a0a0a]">
                                      {item.ten_mon}
                                    </span>
                                    <span className="font-mono text-[11px] text-[#595959]">
                                      [{item.tram_che_bien === "QUAY_BIA" ? "Quầy bia" : "Bếp nóng"}]
                                    </span>
                                    <span className={`rounded border px-2 py-0.5 font-mono text-[11px] ${kdsMeta.cls}`}>
                                      {kdsMeta.label}
                                    </span>
                                  </div>
                                  <p className="mt-1 font-mono text-xs text-[#595959]">
                                    {item.so_luong} {item.don_vi_tinh} × {formatVnd(item.don_gia_tai_thoi_diem_goi)}{" "}
                                    = <strong className="text-[#0a0a0a]">{formatVnd(item.thanh_tien)}</strong>
                                    {item.ghi_chu ? ` · Ghi chú: ${item.ghi_chu}` : ""}
                                  </p>
                                  {item.trang_thai === "DA_HUY" && (
                                    <p className="mt-1 text-xs text-[#d92b21]">
                                      Lý do hủy: {item.ly_do_huy}
                                      {item.ten_nguoi_duyet_huy
                                        ? ` · Quản lý duyệt: ${item.ten_nguoi_duyet_huy}`
                                        : " · Hủy trực tiếp trước chế biến"}
                                    </p>
                                  )}
                                </div>

                                <div className="flex shrink-0 items-center gap-1.5">
                                  {canModify && (
                                    <>
                                      <button
                                        type="button"
                                        disabled={busy}
                                        onClick={() => void handleQuickAdjustQty(item, -1)}
                                        className="flex h-9 w-9 items-center justify-center rounded border border-black/20 hover:bg-[#f2f2f2]"
                                        title="Giảm số lượng"
                                      >
                                        <Minus className="h-3.5 w-3.5" />
                                      </button>
                                      <button
                                        type="button"
                                        disabled={busy}
                                        onClick={() => void handleQuickAdjustQty(item, 1)}
                                        className="flex h-9 w-9 items-center justify-center rounded border border-black/20 hover:bg-[#f2f2f2]"
                                        title="Tăng số lượng"
                                      >
                                        <Plus className="h-3.5 w-3.5" />
                                      </button>
                                    </>
                                  )}
                                  {canCancel && (
                                    <button
                                      type="button"
                                      disabled={busy}
                                      onClick={() => {
                                        setCancelTarget(item);
                                        setCancelReason("");
                                        setMgrUsername("");
                                        setMgrPassword("");
                                      }}
                                      className={`inline-flex h-9 items-center gap-1.5 rounded border px-3 text-xs font-medium ${
                                        requiresManager
                                          ? "border-[#d92b21] bg-[#fef3f2] text-[#d92b21] hover:bg-[#fee4e2]"
                                          : "border-black/20 bg-white text-[#0a0a0a] hover:bg-[#f2f2f2]"
                                      }`}
                                    >
                                      {requiresManager ? (
                                        <ShieldAlert className="h-3.5 w-3.5" />
                                      ) : (
                                        <Trash2 className="h-3.5 w-3.5" />
                                      )}
                                      {requiresManager ? "Hủy (QL duyệt)" : "Hủy món"}
                                    </button>
                                  )}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* TAB 3: CHUYỂN / GỘP / TÁCH BÀN (2.4) */}
              {activeTab === "TABLES" && (
                <div className="space-y-6 p-5">
                  {/* 3.1 Chuyển bàn */}
                  <form onSubmit={handleTransfer} className="space-y-3 rounded-lg border border-black/15 p-4">
                    <h3 className="flex items-center gap-2 text-sm font-semibold text-[#0a0a0a]">
                      <ArrowRightLeft className="h-4 w-4 text-[#d92b21]" />
                      Chuyển bàn (Trả bàn cũ về Trống → Khóa bàn mới)
                    </h3>
                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                      <select
                        value={transferSrcBan}
                        onChange={(e) => setTransferSrcBan(e.target.value)}
                        className="h-10 rounded-lg border border-black/20 px-3 text-sm"
                        required
                      >
                        <option value="">Chọn bàn nguồn...</option>
                        {selectedOrder.danh_sach_ban.map((b) => (
                          <option key={b.ma_ban} value={b.ma_ban}>
                            {b.so_ban} ({b.ten_khu_vuc})
                          </option>
                        ))}
                      </select>
                      <select
                        value={transferDstBan}
                        onChange={(e) => setTransferDstBan(e.target.value)}
                        className="h-10 rounded-lg border border-black/20 px-3 text-sm"
                        required
                      >
                        <option value="">Chọn bàn TRỐNG đích...</option>
                        {emptyTables.map((t) => (
                          <option key={t.ma_ban} value={t.ma_ban}>
                            {t.so_ban} · {t.ten_khu_vuc} ({t.suc_chua} chỗ)
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={transferNote}
                        onChange={(e) => setTransferNote(e.target.value)}
                        placeholder="Lý do (vd: trời mưa vào nhà)"
                        className="h-10 rounded-lg border border-black/20 px-3 text-sm"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={busy || !transferSrcBan || !transferDstBan}
                      className="inline-flex h-10 items-center gap-2 rounded-lg bg-[#0a0a0a] px-4 text-sm font-medium text-white hover:bg-[#262626] disabled:opacity-40"
                    >
                      Xác nhận chuyển bàn
                    </button>
                  </form>

                  {/* 3.2 Gộp bàn / Gộp đơn */}
                  <form onSubmit={handleMerge} className="space-y-3 rounded-lg border border-black/15 p-4">
                    <h3 className="flex items-center gap-2 text-sm font-semibold text-[#0a0a0a]">
                      <GitMerge className="h-4 w-4 text-[#d92b21]" />
                      Gộp thêm bàn trống hoặc Gộp 2 đơn đang mở
                    </h3>
                    <div className="space-y-2">
                      <p className="text-xs font-medium text-[#595959]">Ghép thêm bàn trống vào đơn này:</p>
                      <div className="flex flex-wrap gap-2">
                        {emptyTables.map((t) => {
                          const checked = mergeExtraBanIds.includes(t.ma_ban);
                          return (
                            <button
                              key={t.ma_ban}
                              type="button"
                              onClick={() =>
                                setMergeExtraBanIds((prev) =>
                                  checked ? prev.filter((id) => id !== t.ma_ban) : [...prev, t.ma_ban]
                                )
                              }
                              className={`h-9 rounded-lg border px-3 font-mono text-xs ${
                                checked
                                  ? "border-[#d92b21] bg-[#fef3f2] text-[#d92b21]"
                                  : "border-black/15 bg-white text-[#0a0a0a]"
                              }`}
                            >
                              {checked ? "✓ " : "+ "}
                              {t.so_ban}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-medium text-[#595959]">
                        Hoặc gộp toàn bộ 1 đơn đang mở khác vào đơn {selectedOrder.ma_don_code}:
                      </label>
                      <select
                        value={mergeSourceOrderId}
                        onChange={(e) => setMergeSourceOrderId(e.target.value)}
                        className="h-10 w-full rounded-lg border border-black/20 px-3 text-sm sm:w-96"
                      >
                        <option value="">-- Không gộp đơn khác --</option>
                        {otherOpenOrders.map((o) => (
                          <option key={o.ma_don} value={o.ma_don}>
                            {o.ma_don_code} · Bàn {o.danh_sach_ban.map((b) => b.so_ban).join("+")} (
                            {formatVnd(o.tong_tien_tam_tinh)})
                          </option>
                        ))}
                      </select>
                    </div>
                    <button
                      type="submit"
                      disabled={busy || (mergeExtraBanIds.length === 0 && !mergeSourceOrderId)}
                      className="inline-flex h-10 items-center gap-2 rounded-lg bg-[#0a0a0a] px-4 text-sm font-medium text-white hover:bg-[#262626] disabled:opacity-40"
                    >
                      Xác nhận gộp
                    </button>
                  </form>

                  {/* 3.3 Tách bàn / Tách đơn tại chỗ (tuân thủ QT1) */}
                  <form onSubmit={handleSplit} className="space-y-3 rounded-lg border border-black/15 p-4">
                    <h3 className="flex items-center gap-2 text-sm font-semibold text-[#0a0a0a]">
                      <Scissors className="h-4 w-4 text-[#d92b21]" />
                      Tách bàn / Tách đơn thanh toán riêng tại chỗ (Tuân thủ QT1)
                    </h3>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => setSplitMode("TACH_DON_TAI_CHO")}
                        className={`h-9 rounded-lg border px-3 text-xs font-medium ${
                          splitMode === "TACH_DON_TAI_CHO"
                            ? "border-[#0a0a0a] bg-[#0a0a0a] text-white"
                            : "border-black/15 bg-white text-[#595959]"
                        }`}
                      >
                        Tách đơn thanh toán riêng tại chỗ (CHO_THANH_TOAN)
                      </button>
                      <button
                        type="button"
                        onClick={() => setSplitMode("TACH_BAN")}
                        className={`h-9 rounded-lg border px-3 text-xs font-medium ${
                          splitMode === "TACH_BAN"
                            ? "border-[#0a0a0a] bg-[#0a0a0a] text-white"
                            : "border-black/15 bg-white text-[#595959]"
                        }`}
                      >
                        Tách sang bàn đích
                      </button>
                    </div>

                    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                      {splitMode === "TACH_BAN" && (
                        <select
                          value={splitDstBan}
                          onChange={(e) => setSplitDstBan(e.target.value)}
                          className="h-10 rounded-lg border border-black/20 px-3 text-sm"
                          required
                        >
                          <option value="">Chọn bàn trống hoặc bàn tách từ cụm...</option>
                          {selectedOrder.danh_sach_ban.length > 1 &&
                            selectedOrder.danh_sach_ban.map((b) => (
                              <option key={b.ma_ban} value={b.ma_ban}>
                                [Tách từ cụm] {b.so_ban}
                              </option>
                            ))}
                          {emptyTables.map((t) => (
                            <option key={t.ma_ban} value={t.ma_ban}>
                              [Bàn trống] {t.so_ban} ({t.ten_khu_vuc})
                            </option>
                          ))}
                        </select>
                      )}
                      <input
                        type="number"
                        min={1}
                        value={splitGuests}
                        onChange={(e) => setSplitGuests(e.target.value)}
                        placeholder="Số khách tách"
                        className="h-10 rounded-lg border border-black/20 px-3 text-sm"
                      />
                    </div>

                    <div className="space-y-2">
                      <p className="text-xs font-medium text-[#595959]">Chọn số lượng từng món cần tách:</p>
                      {splittableItems.map((it) => {
                        const qty = splitSelection[it.ma_chi_tiet] ?? 0;
                        return (
                          <div
                            key={it.ma_chi_tiet}
                            className="flex items-center justify-between rounded border border-black/12 px-3 py-2 text-sm"
                          >
                            <span>
                              Đợt {it.dot_goi} · {it.ten_mon}{" "}
                              <span className="font-mono text-xs text-[#595959]">(đang có {it.so_luong})</span>
                            </span>
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() =>
                                  setSplitSelection((prev) => ({
                                    ...prev,
                                    [it.ma_chi_tiet]: Math.max(0, (prev[it.ma_chi_tiet] ?? 0) - 1),
                                  }))
                                }
                                className="flex h-8 w-8 items-center justify-center rounded border border-black/20"
                              >
                                <Minus className="h-3.5 w-3.5" />
                              </button>
                              <span className="w-6 text-center font-mono text-sm">{qty}</span>
                              <button
                                type="button"
                                onClick={() =>
                                  setSplitSelection((prev) => ({
                                    ...prev,
                                    [it.ma_chi_tiet]: Math.min(it.so_luong, (prev[it.ma_chi_tiet] ?? 0) + 1),
                                  }))
                                }
                                className="flex h-8 w-8 items-center justify-center rounded border border-black/20"
                              >
                                <Plus className="h-3.5 w-3.5" />
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>

                    <button
                      type="submit"
                      disabled={busy}
                      className="inline-flex h-10 items-center gap-2 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219] disabled:opacity-40"
                    >
                      Thực hiện tách
                    </button>
                  </form>
                </div>
              )}

              {/* TAB 4: LỊCH SỬ BIẾN ĐỘNG BÀN */}
              {activeTab === "HISTORY" && (
                <div className="space-y-2.5 p-5">
                  {history.length === 0 ? (
                    <p className="text-sm text-[#595959]">Chưa có lịch sử biến động.</p>
                  ) : (
                    history.map((h) => (
                      <div
                        key={h.ma_lich_su}
                        className="flex items-start justify-between gap-3 rounded-lg border border-black/12 p-3 text-sm"
                      >
                        <div>
                          <span className="rounded border border-black/15 bg-[#f2f2f2] px-2 py-0.5 font-mono text-[11px] font-medium">
                            {EVENT_LABELS[h.loai_bien_dong]}
                          </span>
                          <p className="mt-1.5 text-[#0a0a0a]">{h.chi_tiet}</p>
                          {h.ten_nguoi_thuc_hien && (
                            <p className="mt-0.5 font-mono text-[11px] text-[#595959]">
                              Thực hiện: {h.ten_nguoi_thuc_hien}
                            </p>
                          )}
                        </div>
                        <span className="shrink-0 font-mono text-xs text-[#595959]">
                          {formatTime(h.thoi_gian)}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          )}
        </section>
      </div>

      {/* Modal Mở bàn mới (2.1) */}
      {showOpenModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form
            onSubmit={handleOpenOrder}
            className="w-full max-w-lg space-y-4 rounded-xl border border-black/20 bg-white p-6"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-[#0a0a0a]">2.1 Mở bàn &amp; Tiếp nhận khách</h2>
              <button type="button" onClick={() => setShowOpenModal(false)}>
                <X className="h-5 w-5 text-[#595959]" />
              </button>
            </div>
            <div>
              <p className="mb-2 text-xs font-medium text-[#595959]">
                Chọn 1 hoặc nhiều bàn sẵn sàng (TRỐNG / ĐÃ ĐẶT — tuân thủ QT1):
              </p>
              <div className="grid max-h-48 grid-cols-3 gap-2 overflow-y-auto">
                {availableTablesToOpen.map((t) => {
                  const sel = openSelectedBanIds.includes(t.ma_ban);
                  return (
                    <button
                      key={t.ma_ban}
                      type="button"
                      onClick={() =>
                        setOpenSelectedBanIds((prev) =>
                          sel ? prev.filter((id) => id !== t.ma_ban) : [...prev, t.ma_ban]
                        )
                      }
                      className={`rounded-lg border p-2.5 text-left text-xs ${
                        sel
                          ? "border-[#d92b21] bg-[#fef3f2] text-[#d92b21]"
                          : "border-black/15 bg-white text-[#0a0a0a]"
                      }`}
                    >
                      <p className="font-mono font-semibold">{t.so_ban}</p>
                      <p className="text-[11px] text-[#595959]">
                        {t.suc_chua} chỗ · {t.trang_thai === "DA_DAT" ? "Đã đặt" : "Trống"}
                      </p>
                    </button>
                  );
                })}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-[#595959]">Số khách</label>
                <input
                  type="number"
                  min={1}
                  value={openGuests}
                  onChange={(e) => setOpenGuests(e.target.value)}
                  className="h-10 w-full rounded-lg border border-black/20 px-3 text-sm"
                  required
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-[#595959]">Ghi chú bàn</label>
                <input
                  type="text"
                  value={openNote}
                  onChange={(e) => setOpenNote(e.target.value)}
                  placeholder="VD: Khách quen, ngồi gần quạt"
                  className="h-10 w-full rounded-lg border border-black/20 px-3 text-sm"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowOpenModal(false)}
                className="h-10 rounded-lg border border-black/20 px-4 text-sm font-medium"
              >
                Đóng
              </button>
              <button
                type="submit"
                disabled={busy || openSelectedBanIds.length === 0}
                className="h-10 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219] disabled:opacity-40"
              >
                Xác nhận mở bàn
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Modal Hủy món có kiểm soát — Inline Manager Override (2.3) */}
      {cancelTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <form
            onSubmit={handleConfirmCancel}
            className="w-full max-w-md space-y-4 rounded-xl border border-black/20 bg-white p-6"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-[#0a0a0a]">2.3 Hủy món có kiểm soát</h2>
              <button type="button" onClick={() => setCancelTarget(null)}>
                <X className="h-5 w-5 text-[#595959]" />
              </button>
            </div>
            <div className="rounded-lg bg-[#f2f2f2] p-3 text-sm">
              <p className="font-medium text-[#0a0a0a]">
                {cancelTarget.ten_mon} (SL: {cancelTarget.so_luong})
              </p>
              <p className="font-mono text-xs text-[#595959]">
                Trạng thái hiện tại: {KDS_STATUS_META[cancelTarget.trang_thai].label}
              </p>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-[#595959]">Lý do hủy món *</label>
              <input
                type="text"
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                placeholder="VD: Khách đổi ý / Chờ lâu / Món ra sai yêu cầu"
                className="h-10 w-full rounded-lg border border-black/20 px-3 text-sm"
                required
              />
            </div>

            {(cancelTarget.trang_thai === "DANG_LAM" || cancelTarget.trang_thai === "DA_RA_MON") &&
              user?.vai_tro !== "QUAN_LY" && (
                <div className="space-y-3 rounded-lg border border-[#d92b21]/30 bg-[#fef3f2] p-3.5">
                  <p className="text-xs font-semibold text-[#d92b21]">
                    Yêu cầu Quản lý xác nhận trực tiếp tại chỗ (Manager Override)
                  </p>
                  <input
                    type="text"
                    value={mgrUsername}
                    onChange={(e) => setMgrUsername(e.target.value)}
                    placeholder="Tài khoản Quản lý (vd: quanly01)"
                    className="h-10 w-full rounded-lg border border-black/20 bg-white px-3 text-sm"
                    required
                  />
                  <input
                    type="password"
                    value={mgrPassword}
                    onChange={(e) => setMgrPassword(e.target.value)}
                    placeholder="Mật khẩu Quản lý"
                    className="h-10 w-full rounded-lg border border-black/20 bg-white px-3 text-sm"
                    required
                  />
                </div>
              )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setCancelTarget(null)}
                className="h-10 rounded-lg border border-black/20 px-4 text-sm font-medium"
              >
                Quay lại
              </button>
              <button
                type="submit"
                disabled={busy}
                className="h-10 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219] disabled:opacity-40"
              >
                Xác nhận hủy món
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
