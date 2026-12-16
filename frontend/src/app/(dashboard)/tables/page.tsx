"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Plus, RefreshCw, Trash2, Users } from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import { useStoredUser } from "@/lib/auth";
import {
  createArea,
  createTable,
  deleteTable,
  fetchAreas,
  fetchTables,
  patchTableStatus,
  type AreaItem,
  type TableItem,
  type TableStatus,
} from "@/lib/m1Api";
import { getSupabaseClient } from "@/lib/supabase";

const STATUS_META: Record<
  TableStatus,
  { label: string; badgeClass: string; borderClass: string }
> = {
  TRONG: {
    label: "Trống",
    badgeClass: "border-black/20 bg-white text-[#0a0a0a]",
    borderClass: "border-t-2 border-t-[#0a0a0a]",
  },
  DANG_PHUC_VU: {
    label: "Đang phục vụ",
    badgeClass: "border-[#d92b21]/30 bg-[#fef3f2] text-[#d92b21]",
    borderClass: "border-t-2 border-t-[#d92b21]",
  },
  DA_DAT: {
    label: "Đã đặt",
    badgeClass: "border-[#9a5200]/30 bg-[#fff8eb] text-[#9a5200]",
    borderClass: "border-t-2 border-t-[#9a5200]",
  },
  CHO_THANH_TOAN: {
    label: "Chờ thanh toán",
    badgeClass: "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]",
    borderClass: "border-t-2 border-t-[#136f3a]",
  },
};

export default function TablesPage() {
  const user = useStoredUser();
  const [areas, setAreas] = useState<AreaItem[]>([]);
  const [tables, setTables] = useState<TableItem[]>([]);
  const [selectedAreaId, setSelectedAreaId] = useState<string>("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [realtimeLive, setRealtimeLive] = useState(false);

  // Forms cho QUAN_LY
  const [showAreaForm, setShowAreaForm] = useState(false);
  const [newAreaName, setNewAreaName] = useState("");
  const [newAreaDesc, setNewAreaDesc] = useState("");
  const [newAreaOrder, setNewAreaOrder] = useState("4");

  const [showTableForm, setShowTableForm] = useState(false);
  const [newTableCode, setNewTableCode] = useState("");
  const [newTableSeats, setNewTableSeats] = useState("4");
  const [newTableAreaId, setNewTableAreaId] = useState("");

  const loadData = useCallback(async () => {
    try {
      const [areaData, tableData] = await Promise.all([fetchAreas(), fetchTables()]);
      setError(null);
      setAreas(areaData);
      setTables(tableData);
      if (areaData.length > 0) {
        setNewTableAreaId((prev) => prev || areaData[0].ma_khu_vuc);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError("Phiên đăng nhập chưa được thiết lập hoặc đã hết hạn. Vui lòng đăng nhập lại.");
      } else {
        setError(err instanceof Error ? err.message : "Không thể tải sơ đồ bàn.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([fetchAreas(), fetchTables()])
      .then(([areaData, tableData]) => {
        if (cancelled) return;
        setError(null);
        setAreas(areaData);
        setTables(tableData);
        if (areaData.length > 0) {
          setNewTableAreaId((prev) => prev || areaData[0].ma_khu_vuc);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        if (err instanceof ApiError && err.status === 401) {
          setError("Phiên đăng nhập chưa được thiết lập hoặc đã hết hạn. Vui lòng đăng nhập lại.");
        } else {
          setError(err instanceof Error ? err.message : "Không thể tải sơ đồ bàn.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Đăng ký Supabase Realtime kênh table-status-updates nếu đã cấu hình NEXT_PUBLIC_SUPABASE_*
  useEffect(() => {
    const supabase = getSupabaseClient();
    if (!supabase) return;
    const channel = supabase
      .channel("table-status-updates")
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "ban" },
        () => {
          void loadData();
        }
      )
      .subscribe((status) => {
        setRealtimeLive(status === "SUBSCRIBED");
      });

    return () => {
      void supabase.removeChannel(channel);
    };
  }, [loadData]);

  const counts = useMemo(() => {
    const map: Record<TableStatus, number> = {
      TRONG: 0,
      DANG_PHUC_VU: 0,
      DA_DAT: 0,
      CHO_THANH_TOAN: 0,
    };
    for (const t of tables) map[t.trang_thai]++;
    return map;
  }, [tables]);

  const filteredTables = useMemo(() => {
    if (selectedAreaId === "ALL") return tables;
    return tables.filter((t) => t.ma_khu_vuc === selectedAreaId);
  }, [tables, selectedAreaId]);

  const isManager = user?.vai_tro === "QUAN_LY";

  async function handleStatusChange(table: TableItem, nextStatus: TableStatus) {
    setError(null);
    setNotice(null);
    try {
      await patchTableStatus(table.ma_ban, nextStatus);
      setNotice(`Đã cập nhật bàn ${table.so_ban} → ${STATUS_META[nextStatus].label}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể đổi trạng thái bàn.");
    }
  }

  async function handleDeleteTable(table: TableItem) {
    setError(null);
    setNotice(null);
    try {
      await deleteTable(table.ma_ban);
      setNotice(`Đã xóa bàn ${table.so_ban}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể xóa bàn.");
    }
  }

  async function handleCreateArea(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await createArea({
        ten_khu_vuc: newAreaName.trim(),
        mo_ta: newAreaDesc.trim() || undefined,
        thu_tu: Number(newAreaOrder) || 1,
      });
      setNewAreaName("");
      setNewAreaDesc("");
      setShowAreaForm(false);
      setNotice("Đã thêm khu vực mới.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo khu vực.");
    }
  }

  async function handleCreateTable(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await createTable({
        so_ban: newTableCode.trim(),
        suc_chua: Number(newTableSeats) || 4,
        ma_khu_vuc: newTableAreaId,
      });
      setNewTableCode("");
      setShowTableForm(false);
      setNotice("Đã thêm bàn mới.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể thêm bàn.");
    }
  }

  return (
    <div className="enter-once space-y-8">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 border-b border-black/12 pb-6 sm:flex-row sm:items-end">
        <div>
          <p className="font-mono text-[13px] text-[#595959]">Module 1 · UC02 · Quản lý khu vực &amp; bàn</p>
          <h1 className="mt-1 text-3xl font-medium tracking-[-0.03em]">Sơ đồ khu vực &amp; trạng thái bàn</h1>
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
            onClick={() => void loadData()}
            className="inline-flex h-11 items-center gap-2 rounded-lg border border-black/24 bg-white px-4 text-sm font-medium hover:bg-[#f2f2f2]"
          >
            <RefreshCw className="h-4 w-4" />
            Làm mới
          </button>
          {isManager && (
            <>
              <button
                type="button"
                onClick={() => {
                  setShowAreaForm((v) => !v);
                  setShowTableForm(false);
                }}
                className="inline-flex h-11 items-center gap-2 rounded-lg border border-black/24 bg-white px-4 text-sm font-medium hover:bg-[#f2f2f2]"
              >
                <Plus className="h-4 w-4" />
                Thêm khu vực
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowTableForm((v) => !v);
                  setShowAreaForm(false);
                }}
                className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219]"
              >
                <Plus className="h-4 w-4" />
                Thêm bàn
              </button>
            </>
          )}
        </div>
      </div>

      {/* KPI Bar */}
      <section className="grid grid-cols-2 gap-4 sm:grid-cols-4" aria-label="Thống kê trạng thái bàn">
        {(Object.keys(STATUS_META) as TableStatus[]).map((statusKey) => (
          <div key={statusKey} className={`bg-[#f2f2f2] px-4 py-3.5 rounded-lg ${STATUS_META[statusKey].borderClass}`}>
            <p className="text-[13px] text-[#595959]">{STATUS_META[statusKey].label}</p>
            <p className="mt-1 text-2xl font-medium tracking-tight">{counts[statusKey]} bàn</p>
          </div>
        ))}
      </section>

      {/* Thông báo / Lỗi */}
      {error && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#b42318]/25 bg-[#fef3f2] px-4 py-3 text-sm text-[#b42318]">
          <span>{error}</span>
          <Link href="/login" className="font-medium underline">
            Đi tới trang Đăng nhập
          </Link>
        </div>
      )}
      {notice && (
        <div className="rounded-lg border border-[#136f3a]/25 bg-[#eef8f2] px-4 py-3 text-sm text-[#136f3a]">
          {notice}
        </div>
      )}

      {/* Forms Quản lý (Khu vực / Bàn) */}
      {isManager && showAreaForm && (
        <form
          onSubmit={handleCreateArea}
          className="grid grid-cols-1 gap-4 rounded-xl border border-black/15 bg-[#f2f2f2] p-5 sm:grid-cols-4 sm:items-end"
        >
          <div className="sm:col-span-1">
            <label htmlFor="area-name" className="mb-1 block text-sm font-medium">
              Tên khu vực
            </label>
            <input
              id="area-name"
              required
              value={newAreaName}
              onChange={(e) => setNewAreaName(e.target.value)}
              placeholder="Ví dụ: Tầng 2 Ban công"
              className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
            />
          </div>
          <div className="sm:col-span-2">
            <label htmlFor="area-desc" className="mb-1 block text-sm font-medium">
              Mô tả
            </label>
            <input
              id="area-desc"
              value={newAreaDesc}
              onChange={(e) => setNewAreaDesc(e.target.value)}
              placeholder="Ghi chú đặc điểm khu vực"
              className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
            />
          </div>
          <div className="flex gap-2">
            <input
              aria-label="Thứ tự hiển thị"
              type="number"
              min={1}
              value={newAreaOrder}
              onChange={(e) => setNewAreaOrder(e.target.value)}
              className="h-12 w-20 rounded-lg border border-black/24 bg-white px-3 text-base"
            />
            <button
              type="submit"
              className="h-12 flex-1 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219]"
            >
              Lưu khu vực
            </button>
          </div>
        </form>
      )}

      {isManager && showTableForm && (
        <form
          onSubmit={handleCreateTable}
          className="grid grid-cols-1 gap-4 rounded-xl border border-black/15 bg-[#f2f2f2] p-5 sm:grid-cols-4 sm:items-end"
        >
          <div>
            <label htmlFor="tbl-code" className="mb-1 block text-sm font-medium">
              Số bàn
            </label>
            <input
              id="tbl-code"
              required
              value={newTableCode}
              onChange={(e) => setNewTableCode(e.target.value)}
              placeholder="Ví dụ: SV06"
              className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
            />
          </div>
          <div>
            <label htmlFor="tbl-seats" className="mb-1 block text-sm font-medium">
              Sức chứa (khách)
            </label>
            <input
              id="tbl-seats"
              type="number"
              min={1}
              max={50}
              required
              value={newTableSeats}
              onChange={(e) => setNewTableSeats(e.target.value)}
              className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
            />
          </div>
          <div>
            <label htmlFor="tbl-area" className="mb-1 block text-sm font-medium">
              Thuộc khu vực
            </label>
            <select
              id="tbl-area"
              value={newTableAreaId}
              onChange={(e) => setNewTableAreaId(e.target.value)}
              className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
            >
              {areas.map((a) => (
                <option key={a.ma_khu_vuc} value={a.ma_khu_vuc}>
                  {a.ten_khu_vuc}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            className="h-12 rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219]"
          >
            Tạo bàn mới
          </button>
        </form>
      )}

      {/* Tabs Khu vực */}
      <div className="flex flex-wrap gap-2 border-b border-black/12 pb-3" role="tablist" aria-label="Lọc theo khu vực">
        <button
          type="button"
          role="tab"
          aria-selected={selectedAreaId === "ALL"}
          onClick={() => setSelectedAreaId("ALL")}
          className={`min-h-[44px] rounded-lg px-4 text-sm font-medium transition-colors ${
            selectedAreaId === "ALL"
              ? "bg-[#0a0a0a] text-white"
              : "bg-[#f2f2f2] text-[#0a0a0a] hover:bg-black/10"
          }`}
        >
          Tất cả ({tables.length})
        </button>
        {areas.map((area) => (
          <button
            key={area.ma_khu_vuc}
            type="button"
            role="tab"
            aria-selected={selectedAreaId === area.ma_khu_vuc}
            onClick={() => setSelectedAreaId(area.ma_khu_vuc)}
            className={`min-h-[44px] rounded-lg px-4 text-sm font-medium transition-colors ${
              selectedAreaId === area.ma_khu_vuc
                ? "bg-[#0a0a0a] text-white"
                : "bg-[#f2f2f2] text-[#0a0a0a] hover:bg-black/10"
            }`}
          >
            {area.ten_khu_vuc} ({area.ban_trong}/{area.tong_ban} trống)
          </button>
        ))}
      </div>

      {/* Lưới bàn */}
      {loading ? (
        <p className="text-sm text-[#595959]">Đang tải sơ đồ bàn...</p>
      ) : filteredTables.length === 0 ? (
        <p className="rounded-xl border border-black/12 bg-[#f2f2f2] p-6 text-sm text-[#595959]">
          Chưa có bàn nào trong khu vực này.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filteredTables.map((tbl) => {
            const meta = STATUS_META[tbl.trang_thai];
            return (
              <article
                key={tbl.ma_ban}
                className={`flex flex-col justify-between rounded-xl border border-black/12 bg-white p-5 transition-transform hover:-translate-y-0.5 ${meta.borderClass}`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h2 className="text-xl font-semibold tracking-tight">{tbl.so_ban}</h2>
                      <p className="text-sm text-[#595959]">{tbl.ten_khu_vuc}</p>
                    </div>
                    <span className={`rounded-md border px-2.5 py-1 text-xs font-medium ${meta.badgeClass}`}>
                      {meta.label}
                    </span>
                  </div>
                  <div className="mt-4 flex items-center gap-1.5 font-mono text-[13px] text-[#595959]">
                    <Users className="h-4 w-4" />
                    <span>Sức chứa {tbl.suc_chua} khách</span>
                  </div>
                  {tbl.ghi_chu && (
                    <p className="mt-2 text-sm text-[#595959]">{tbl.ghi_chu}</p>
                  )}
                </div>

                <div className="mt-5 flex flex-wrap gap-2 border-t border-black/12 pt-4">
                  {tbl.trang_thai === "TRONG" && (
                    <button
                      type="button"
                      onClick={() => void handleStatusChange(tbl, "DANG_PHUC_VU")}
                      className="min-h-[44px] flex-1 rounded-lg bg-[#d92b21] px-3 text-sm font-medium text-white hover:bg-[#b82219]"
                    >
                      Mở bàn
                    </button>
                  )}
                  {tbl.trang_thai === "DANG_PHUC_VU" && (
                    <>
                      <Link
                        href="/service"
                        className="inline-flex min-h-[44px] flex-1 items-center justify-center whitespace-nowrap rounded-lg bg-[#d92b21] px-3 text-sm font-medium text-white hover:bg-[#b82219]"
                      >
                        Gọi món
                      </Link>
                      <button
                        type="button"
                        onClick={() => void handleStatusChange(tbl, "CHO_THANH_TOAN")}
                        className="min-h-[44px] whitespace-nowrap rounded-lg border border-black/24 px-3 text-sm font-medium hover:bg-[#f2f2f2]"
                      >
                        Báo tính tiền
                      </button>
                    </>
                  )}
                  {tbl.trang_thai === "DA_DAT" && (
                    <Link
                      href="/reservations"
                      className="inline-flex min-h-[44px] flex-1 items-center justify-center rounded-lg border border-black/24 px-3 text-sm font-medium hover:bg-[#f2f2f2]"
                    >
                      Xem lịch đặt
                    </Link>
                  )}
                  {tbl.trang_thai === "CHO_THANH_TOAN" && (
                    <button
                      type="button"
                      onClick={() => void handleStatusChange(tbl, "TRONG")}
                      className="min-h-[44px] flex-1 rounded-lg border border-black/24 px-3 text-sm font-medium hover:bg-[#f2f2f2]"
                    >
                      Giải phóng bàn
                    </button>
                  )}
                  {isManager && (
                    <button
                      type="button"
                      onClick={() => void handleDeleteTable(tbl)}
                      aria-label={`Xóa bàn ${tbl.so_ban}`}
                      title="Xóa bàn"
                      className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border border-black/20 text-[#595959] hover:border-[#b42318] hover:text-[#b42318]"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
