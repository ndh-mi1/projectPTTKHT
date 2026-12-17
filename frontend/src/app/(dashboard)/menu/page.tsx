"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  Beer,
  Edit3,
  Flame,
  LogIn,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import { useStoredUser } from "@/lib/auth";
import {
  createCategory,
  createMenuItem,
  deleteMenuItem,
  fetchCategories,
  fetchMenuItems,
  patchMenuAvailability,
  updateMenuItem,
  type CategoryItem,
  type MenuItem,
  type StationType,
} from "@/lib/m3Api";
import { getSupabaseClient } from "@/lib/supabase";

const STATION_META: Record<StationType, { label: string; badgeClass: string }> = {
  QUAY_BIA: {
    label: "Quầy bia",
    badgeClass: "border-[#9a5200]/30 bg-[#fff8eb] text-[#9a5200]",
  },
  BEP_NONG: {
    label: "Bếp nóng",
    badgeClass: "border-[#d92b21]/30 bg-[#fef3f2] text-[#d92b21]",
  },
};

function formatVnd(amount: number): string {
  return `${amount.toLocaleString("vi-VN")}đ`;
}

export default function MenuPage() {
  const user = useStoredUser();
  const isManager = user?.vai_tro === "QUAN_LY";
  const canToggleStock =
    user?.vai_tro === "QUAN_LY" || user?.vai_tro === "BEP_QUAY_BIA";

  const [categories, setCategories] = useState<CategoryItem[]>([]);
  const [items, setItems] = useState<MenuItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [stationFilter, setStationFilter] = useState<StationType | "ALL">("ALL");
  const [categoryFilter, setCategoryFilter] = useState<string>("ALL");
  const [stockFilter, setStockFilter] = useState<"ALL" | "AVAILABLE" | "OUT">("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  // Modal tạo / sửa món
  const [showItemForm, setShowItemForm] = useState(false);
  const [editingItem, setEditingItem] = useState<MenuItem | null>(null);
  const [formCode, setFormCode] = useState("");
  const [formName, setFormName] = useState("");
  const [formCatId, setFormCatId] = useState("");
  const [formUnit, setFormUnit] = useState("Đĩa");
  const [formPrice, setFormPrice] = useState("50000");
  const [formStock, setFormStock] = useState("");
  const [formDesc, setFormDesc] = useState("");

  // Form nhanh tạo danh mục
  const [showCatForm, setShowCatForm] = useState(false);
  const [catName, setCatName] = useState("");
  const [catStation, setCatStation] = useState<StationType>("BEP_NONG");
  const [catOrder, setCatOrder] = useState("5");

  const loadData = useCallback(async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    try {
      setError(null);
      const [catList, itemList] = await Promise.all([
        fetchCategories(),
        fetchMenuItems(),
      ]);
      setCategories(catList);
      setItems(itemList);
      setFormCatId((prev) => prev || (catList[0]?.ma_danh_muc ?? ""));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Không tải được danh sách thực đơn."
      );
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    const supabase = getSupabaseClient();
    if (!supabase || !user) return;
    const channel = supabase
      .channel("m3-menu-updates")
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "mon_an" },
        () => {
          void loadData();
        }
      )
      .subscribe();
    return () => {
      void supabase.removeChannel(channel);
    };
  }, [user, loadData]);

  const filteredItems = useMemo(() => {
    const kw = searchQuery.trim().toLowerCase();
    return items.filter((item) => {
      if (stationFilter !== "ALL" && item.tram_che_bien !== stationFilter) {
        return false;
      }
      if (categoryFilter !== "ALL" && item.ma_danh_muc !== categoryFilter) {
        return false;
      }
      if (stockFilter === "AVAILABLE" && !item.con_mon) return false;
      if (stockFilter === "OUT" && item.con_mon) return false;
      if (
        kw &&
        !item.ten_mon.toLowerCase().includes(kw) &&
        !item.ma_mon_code.toLowerCase().includes(kw)
      ) {
        return false;
      }
      return true;
    });
  }, [items, stationFilter, categoryFilter, stockFilter, searchQuery]);

  const summary = useMemo(() => {
    const available = items.filter((i) => i.con_mon).length;
    const out = items.length - available;
    const quayBia = items.filter((i) => i.tram_che_bien === "QUAY_BIA").length;
    const bepNong = items.filter((i) => i.tram_che_bien === "BEP_NONG").length;
    return { total: items.length, available, out, quayBia, bepNong };
  }, [items]);

  function openCreateItem() {
    setEditingItem(null);
    setFormCode("");
    setFormName("");
    setFormCatId(categories[0]?.ma_danh_muc ?? "");
    setFormUnit("Đĩa");
    setFormPrice("50000");
    setFormStock("");
    setFormDesc("");
    setShowItemForm(true);
  }

  function openEditItem(item: MenuItem) {
    setEditingItem(item);
    setFormCode(item.ma_mon_code);
    setFormName(item.ten_mon);
    setFormCatId(item.ma_danh_muc);
    setFormUnit(item.don_vi_tinh);
    setFormPrice(String(item.don_gia));
    setFormStock(
      item.so_luong_con_lai !== null ? String(item.so_luong_con_lai) : ""
    );
    setFormDesc(item.mo_ta ?? "");
    setShowItemForm(true);
  }

  async function handleToggleAvailability(item: MenuItem) {
    if (!canToggleStock) return;
    setBusyId(item.ma_mon);
    setError(null);
    setNotice(null);
    try {
      const nextState = !item.con_mon;
      const updated = await patchMenuAvailability(item.ma_mon, {
        con_mon: nextState,
      });
      setItems((prev) =>
        prev.map((m) => (m.ma_mon === updated.ma_mon ? updated : m))
      );
      setNotice(
        `Đã chuyển "${updated.ten_mon}" sang ${
          updated.con_mon ? "Còn món" : "Hết món (khóa gọi thêm QT2)"
        }.`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không cập nhật được trạng thái món.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleSubmitItem(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    const parsedPrice = Number(formPrice);
    if (!Number.isFinite(parsedPrice) || parsedPrice <= 0) {
      setError("Đơn giá phải lớn hơn 0đ (không cho phép món 0đ).");
      return;
    }
    const parsedStock =
      formStock.trim() === "" ? null : Number.parseInt(formStock.trim(), 10);
    if (parsedStock !== null && (!Number.isFinite(parsedStock) || parsedStock < 0)) {
      setError("Số lượng tồn phải >= 0 hoặc để trống nếu gạt tay.");
      return;
    }

    setBusyId("item-form");
    try {
      if (editingItem) {
        await updateMenuItem(editingItem.ma_mon, {
          ten_mon: formName,
          ma_danh_muc: formCatId,
          don_vi_tinh: formUnit,
          don_gia: Math.round(parsedPrice),
          so_luong_con_lai: parsedStock,
          mo_ta: formDesc.trim() || null,
        });
        setNotice(`Đã cập nhật món "${formName}".`);
      } else {
        await createMenuItem({
          ma_mon_code: formCode,
          ten_mon: formName,
          ma_danh_muc: formCatId,
          don_vi_tinh: formUnit,
          don_gia: Math.round(parsedPrice),
          so_luong_con_lai: parsedStock,
          mo_ta: formDesc.trim() || null,
        });
        setNotice(`Đã thêm món "${formName}".`);
      }
      setShowItemForm(false);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không lưu được món ăn.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleDeleteItem(item: MenuItem) {
    setBusyId(item.ma_mon);
    setError(null);
    setNotice(null);
    try {
      await deleteMenuItem(item.ma_mon);
      setItems((prev) => prev.filter((m) => m.ma_mon !== item.ma_mon));
      setNotice(`Đã xóa món "${item.ten_mon}".`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không thể xóa món này.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleCreateCategory(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setBusyId("cat-form");
    try {
      await createCategory({
        ten_danh_muc: catName,
        tram_che_bien: catStation,
        thu_tu: Number.parseInt(catOrder, 10) || 1,
      });
      setCatName("");
      setShowCatForm(false);
      setNotice("Đã thêm danh mục mới.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Không tạo được danh mục.");
    } finally {
      setBusyId(null);
    }
  }

  if (!user) {
    return (
      <div className="rounded-xl border border-black/12 bg-white p-8">
        <p className="font-mono text-xs uppercase tracking-wider text-[#595959]">
          Module 3 · Quản lý thực đơn
        </p>
        <h1 className="mt-2 text-2xl font-semibold text-[#0a0a0a]">
          Vui lòng đăng nhập ca làm việc
        </h1>
        <p className="mt-2 text-sm text-[#595959]">
          Cần xác thực tài khoản nhân viên để xem thực đơn và bật/tắt trạng thái còn/hết món.
        </p>
        <Link
          href="/login"
          className="mt-5 inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-[#d92b21] px-4 py-2 text-sm font-medium text-white hover:bg-[#b82219]"
        >
          <LogIn className="h-4 w-4" />
          Đăng nhập ngay
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6 enter-once">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-black/12 pb-5">
        <div>
          <p className="font-mono text-xs uppercase tracking-wider text-[#595959]">
            Module 3 · Gói C · Thực đơn &amp; Tình trạng món (QT2)
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#0a0a0a]">
            Quản lý Thực đơn Nhà hàng Bia hơi
          </h1>
          <p className="mt-1 text-sm text-[#595959]">
            Phân luồng sẵn 2 trạm Quầy rót bia / Bếp nóng, gạt hết món 1 chạm và tùy chọn đếm suất giới hạn.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => void loadData()}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg border border-black/20 bg-white px-3.5 py-2 text-sm font-medium text-[#0a0a0a] hover:bg-[#f2f2f2]"
          >
            <RefreshCw className="h-4 w-4" />
            Làm mới
          </button>
          {isManager && (
            <>
              <button
                type="button"
                onClick={() => setShowCatForm((v) => !v)}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-lg border border-black/20 bg-white px-3.5 py-2 text-sm font-medium text-[#0a0a0a] hover:bg-[#f2f2f2]"
              >
                <Plus className="h-4 w-4" />
                Thêm danh mục
              </button>
              <button
                type="button"
                onClick={openCreateItem}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-[#d92b21] px-4 py-2 text-sm font-medium text-white hover:bg-[#b82219]"
              >
                <Plus className="h-4 w-4" />
                Thêm món mới
              </button>
            </>
          )}
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-black/12 bg-[#f2f2f2]/60 p-4">
          <p className="font-mono text-xs text-[#595959]">Tổng số món</p>
          <p className="mt-1 text-2xl font-semibold text-[#0a0a0a]">{summary.total}</p>
        </div>
        <div className="rounded-xl border border-[#136f3a]/25 bg-[#eef8f2] p-4">
          <p className="font-mono text-xs text-[#136f3a]">Đang còn món</p>
          <p className="mt-1 text-2xl font-semibold text-[#136f3a]">{summary.available}</p>
        </div>
        <div className="rounded-xl border border-[#b42318]/25 bg-[#fef3f2] p-4">
          <p className="font-mono text-xs text-[#b42318]">Đang hết món (QT2)</p>
          <p className="mt-1 text-2xl font-semibold text-[#b42318]">{summary.out}</p>
        </div>
        <div className="rounded-xl border border-black/12 bg-white p-4">
          <p className="font-mono text-xs text-[#595959]">Quầy bia / Bếp nóng</p>
          <p className="mt-1 text-2xl font-semibold text-[#0a0a0a]">
            {summary.quayBia} / {summary.bepNong}
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-[#b42318]/30 bg-[#fef3f2] px-4 py-3 text-sm text-[#b42318]">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-xl border border-[#136f3a]/30 bg-[#eef8f2] px-4 py-3 text-sm text-[#136f3a]">
          {notice}
        </div>
      )}

      {/* Quick Category Form */}
      {isManager && showCatForm && (
        <form
          onSubmit={handleCreateCategory}
          className="grid gap-3 rounded-xl border border-black/15 bg-[#f2f2f2]/60 p-4 sm:grid-cols-4 sm:items-end"
        >
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
              Tên danh mục mới
            </label>
            <input
              required
              value={catName}
              onChange={(e) => setCatName(e.target.value)}
              placeholder="Ví dụ: Lẩu bia hơi"
              className="w-full rounded-lg border border-black/20 bg-white px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
              Trạm chế biến
            </label>
            <select
              value={catStation}
              onChange={(e) => setCatStation(e.target.value as StationType)}
              className="w-full rounded-lg border border-black/20 bg-white px-3 py-2 text-sm"
            >
              <option value="QUAY_BIA">Quầy bia (QUAY_BIA)</option>
              <option value="BEP_NONG">Bếp nóng (BEP_NONG)</option>
            </select>
          </div>
          <div className="flex gap-2">
            <input
              type="number"
              min={1}
              value={catOrder}
              onChange={(e) => setCatOrder(e.target.value)}
              aria-label="Thứ tự hiển thị"
              className="w-20 rounded-lg border border-black/20 bg-white px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={busyId === "cat-form"}
              className="flex-1 rounded-lg bg-[#0a0a0a] px-3 py-2 text-sm font-medium text-white hover:bg-black/80"
            >
              Lưu
            </button>
          </div>
        </form>
      )}

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="inline-flex rounded-lg border border-black/15 bg-[#f2f2f2] p-1">
          {(["ALL", "QUAY_BIA", "BEP_NONG"] as const).map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStationFilter(st)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                stationFilter === st
                  ? "bg-white text-[#0a0a0a] shadow-xs"
                  : "text-[#595959] hover:text-[#0a0a0a]"
              }`}
            >
              {st === "ALL" ? "Tất cả trạm" : STATION_META[st].label}
            </button>
          ))}
        </div>

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="min-h-[40px] rounded-lg border border-black/20 bg-white px-3 py-1.5 text-sm"
        >
          <option value="ALL">Tất cả danh mục</option>
          {categories.map((c) => (
            <option key={c.ma_danh_muc} value={c.ma_danh_muc}>
              {c.ten_danh_muc}
            </option>
          ))}
        </select>

        <select
          value={stockFilter}
          onChange={(e) =>
            setStockFilter(e.target.value as "ALL" | "AVAILABLE" | "OUT")
          }
          className="min-h-[40px] rounded-lg border border-black/20 bg-white px-3 py-1.5 text-sm"
        >
          <option value="ALL">Mọi trạng thái</option>
          <option value="AVAILABLE">Đang còn món</option>
          <option value="OUT">Đang hết món</option>
        </select>

        <div className="relative flex-1 min-w-[220px]">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#595959]" />
          <input
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Tìm theo tên món hoặc mã (M-BIA01...)"
            className="min-h-[40px] w-full rounded-lg border border-black/20 bg-white pl-9 pr-3 text-sm"
          />
        </div>
      </div>

      {/* Menu Table */}
      <div className="overflow-x-auto rounded-xl border border-black/12 bg-white">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-black/12 bg-[#f2f2f2]/70 font-mono text-xs text-[#595959]">
              <th className="px-4 py-3">Mã</th>
              <th className="px-4 py-3">Tên món &amp; Mô tả</th>
              <th className="px-4 py-3">Danh mục / Trạm</th>
              <th className="px-4 py-3">ĐVT</th>
              <th className="px-4 py-3 text-right">Đơn giá</th>
              <th className="px-4 py-3 text-center">Tồn ca</th>
              <th className="px-4 py-3 text-center">Trạng thái</th>
              {(canToggleStock || isManager) && (
                <th className="px-4 py-3 text-right">Thao tác</th>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-black/10">
            {loading ? (
              <tr>
                <td colSpan={8} className="px-4 py-10 text-center text-[#595959]">
                  Đang tải thực đơn...
                </td>
              </tr>
            ) : filteredItems.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-4 py-10 text-center text-[#595959]">
                  Không có món nào khớp bộ lọc hiện tại.
                </td>
              </tr>
            ) : (
              filteredItems.map((item) => {
                const stMeta = STATION_META[item.tram_che_bien];
                const isBusy = busyId === item.ma_mon;
                return (
                  <tr
                    key={item.ma_mon}
                    className={!item.con_mon ? "bg-[#fef3f2]/40" : "hover:bg-[#f2f2f2]/40"}
                  >
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-[#0a0a0a]">
                      {item.ma_mon_code}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-[#0a0a0a]">{item.ten_mon}</p>
                      {item.mo_ta && (
                        <p className="text-xs text-[#595959]">{item.mo_ta}</p>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-col items-start gap-1">
                        <span className="text-xs text-[#0a0a0a]">
                          {item.ten_danh_muc}
                        </span>
                        <span
                          className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] ${stMeta.badgeClass}`}
                        >
                          {item.tram_che_bien === "QUAY_BIA" ? (
                            <Beer className="h-3 w-3" />
                          ) : (
                            <Flame className="h-3 w-3" />
                          )}
                          {stMeta.label}
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-[#595959]">{item.don_vi_tinh}</td>
                    <td className="px-4 py-3 text-right font-mono font-semibold text-[#0a0a0a]">
                      {formatVnd(item.don_gia)}
                    </td>
                    <td className="px-4 py-3 text-center font-mono text-xs">
                      {item.so_luong_con_lai === null ? (
                        <span className="text-[#595959]">Gạt tay</span>
                      ) : (
                        <span
                          className={`rounded-full px-2 py-0.5 font-semibold ${
                            item.so_luong_con_lai > 0
                              ? "bg-[#eef8f2] text-[#136f3a]"
                              : "bg-[#fef3f2] text-[#b42318]"
                          }`}
                        >
                          Còn {item.so_luong_con_lai}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span
                        className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                          item.con_mon
                            ? "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]"
                            : "border-[#b42318]/30 bg-[#fef3f2] text-[#b42318]"
                        }`}
                      >
                        {item.con_mon ? "Còn món" : "Hết món"}
                      </span>
                    </td>
                    {(canToggleStock || isManager) && (
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          {canToggleStock && (
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => void handleToggleAvailability(item)}
                              className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
                                item.con_mon
                                  ? "border-[#b42318]/30 bg-white text-[#b42318] hover:bg-[#fef3f2]"
                                  : "border-[#136f3a]/30 bg-[#136f3a] text-white hover:bg-[#0f582e]"
                              }`}
                            >
                              {item.con_mon ? "Báo hết" : "Mở bán"}
                            </button>
                          )}
                          {isManager && (
                            <>
                              <button
                                type="button"
                                onClick={() => openEditItem(item)}
                                aria-label={`Sửa ${item.ten_mon}`}
                                className="rounded-lg border border-black/15 p-1.5 text-[#0a0a0a] hover:bg-[#f2f2f2]"
                              >
                                <Edit3 className="h-3.5 w-3.5" />
                              </button>
                              <button
                                type="button"
                                disabled={isBusy}
                                onClick={() => void handleDeleteItem(item)}
                                aria-label={`Xóa ${item.ten_mon}`}
                                className="rounded-lg border border-black/15 p-1.5 text-[#b42318] hover:bg-[#fef3f2]"
                              >
                                <Trash2 className="h-3.5 w-3.5" />
                              </button>
                            </>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Create/Edit Item Modal */}
      {showItemForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-black/15 bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-black/10 pb-3">
              <h2 className="text-lg font-semibold text-[#0a0a0a]">
                {editingItem ? `Sửa món ${editingItem.ma_mon_code}` : "Thêm món mới"}
              </h2>
              <button
                type="button"
                onClick={() => setShowItemForm(false)}
                className="rounded-lg p-1.5 text-[#595959] hover:bg-[#f2f2f2]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSubmitItem} className="mt-4 space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                    Mã món
                  </label>
                  <input
                    required
                    disabled={Boolean(editingItem)}
                    value={formCode}
                    onChange={(e) => setFormCode(e.target.value)}
                    placeholder="M-LAU01"
                    className="w-full rounded-lg border border-black/20 px-3 py-2 text-sm disabled:bg-[#f2f2f2]"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                    Danh mục
                  </label>
                  <select
                    value={formCatId}
                    onChange={(e) => setFormCatId(e.target.value)}
                    className="w-full rounded-lg border border-black/20 bg-white px-3 py-2 text-sm"
                  >
                    {categories.map((c) => (
                      <option key={c.ma_danh_muc} value={c.ma_danh_muc}>
                        {c.ten_danh_muc} ({STATION_META[c.tram_che_bien].label})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                  Tên món ăn / đồ uống
                </label>
                <input
                  required
                  value={formName}
                  onChange={(e) => setFormName(e.target.value)}
                  placeholder="Ví dụ: Bò nhúng dấm"
                  className="w-full rounded-lg border border-black/20 px-3 py-2 text-sm"
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                    Đơn vị tính
                  </label>
                  <input
                    required
                    value={formUnit}
                    onChange={(e) => setFormUnit(e.target.value)}
                    className="w-full rounded-lg border border-black/20 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                    Đơn giá (&gt; 0đ)
                  </label>
                  <input
                    required
                    type="number"
                    min={1}
                    value={formPrice}
                    onChange={(e) => setFormPrice(e.target.value)}
                    className="w-full rounded-lg border border-black/20 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                    Số lượng giới hạn
                  </label>
                  <input
                    type="number"
                    min={0}
                    value={formStock}
                    onChange={(e) => setFormStock(e.target.value)}
                    placeholder="Để trống = gạt tay"
                    className="w-full rounded-lg border border-black/20 px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-[#0a0a0a]">
                  Mô tả ngắn
                </label>
                <input
                  value={formDesc}
                  onChange={(e) => setFormDesc(e.target.value)}
                  placeholder="Ghi chú đặc trưng món..."
                  className="w-full rounded-lg border border-black/20 px-3 py-2 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowItemForm(false)}
                  className="rounded-lg border border-black/20 px-4 py-2 text-sm font-medium text-[#0a0a0a] hover:bg-[#f2f2f2]"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={busyId === "item-form"}
                  className="rounded-lg bg-[#d92b21] px-4 py-2 text-sm font-medium text-white hover:bg-[#b82219]"
                >
                  {editingItem ? "Lưu thay đổi" : "Tạo món"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
