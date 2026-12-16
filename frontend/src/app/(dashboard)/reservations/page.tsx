"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { AlertTriangle, CheckCircle2, Clock, XCircle } from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import {
  cancelReservation,
  checkInReservation,
  createReservation,
  expireOverdueReservations,
  fetchReservations,
  fetchTables,
  type ReservationItem,
  type ReservationStatus,
  type TableItem,
} from "@/lib/m1Api";

const RES_STATUS_LABELS: Record<ReservationStatus, { label: string; style: string }> = {
  CHO_DEN: { label: "Chờ khách đến", style: "border-[#9a5200]/30 bg-[#fff8eb] text-[#9a5200]" },
  DA_NHAN_BAN: { label: "Đã nhận bàn", style: "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]" },
  QUA_GIO: { label: "Quá giờ (15p)", style: "border-[#b42318]/30 bg-[#fef3f2] text-[#b42318]" },
  DA_HUY: { label: "Đã hủy", style: "border-black/20 bg-[#f2f2f2] text-[#595959]" },
};

function defaultArrivalLocalInput(): string {
  const d = new Date(Date.now() + 60 * 60 * 1000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export default function ReservationsPage() {
  const [reservations, setReservations] = useState<ReservationItem[]>([]);
  const [tables, setTables] = useState<TableItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<ReservationStatus | "ALL">("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Form đặt bàn mới
  const [maBan, setMaBan] = useState("");
  const [tenKh, setTenKh] = useState("");
  const [sdt, setSdt] = useState("");
  const [arrivalLocal, setArrivalLocal] = useState("");
  const [soKhach, setSoKhach] = useState("4");
  const [ghiChu, setGhiChu] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [resData, tblData] = await Promise.all([
        fetchReservations(statusFilter === "ALL" ? undefined : statusFilter),
        fetchTables(),
      ]);
      setError(null);
      setReservations(resData);
      setTables(tblData);
      if (tblData.length > 0) {
        setMaBan((prev) => prev || tblData.find((t) => t.trang_thai === "TRONG")?.ma_ban || tblData[0].ma_ban);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError("Bạn cần đăng nhập (Phục vụ, Thu ngân hoặc Quản lý) để xem và tạo đặt bàn.");
      } else {
        setError(err instanceof Error ? err.message : "Không thể tải danh sách đặt bàn.");
      }
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetchReservations(statusFilter === "ALL" ? undefined : statusFilter),
      fetchTables(),
    ])
      .then(([resData, tblData]) => {
        if (cancelled) return;
        setError(null);
        setReservations(resData);
        setTables(tblData);
        setArrivalLocal((prev) => prev || defaultArrivalLocalInput());
        if (tblData.length > 0) {
          setMaBan((prev) => prev || tblData.find((t) => t.trang_thai === "TRONG")?.ma_ban || tblData[0].ma_ban);
        }
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setArrivalLocal((prev) => prev || defaultArrivalLocalInput());
        if (err instanceof ApiError && err.status === 401) {
          setError("Bạn cần đăng nhập (Phục vụ, Thu ngân hoặc Quản lý) để xem và tạo đặt bàn.");
        } else {
          setError(err instanceof Error ? err.message : "Không thể tải danh sách đặt bàn.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [statusFilter]);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      await createReservation({
        ma_ban: maBan,
        ten_kh: tenKh.trim(),
        so_dien_thoai: sdt.trim(),
        thoi_gian_den: new Date(arrivalLocal).toISOString(),
        so_khach: Number(soKhach) || 1,
        ghi_chu: ghiChu.trim() || undefined,
      });
      setTenKh("");
      setSdt("");
      setGhiChu("");
      setNotice("Đã tạo phiếu đặt bàn mới và chuyển bàn sang trạng thái Đã đặt.");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo phiếu đặt bàn.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCheckIn(item: ReservationItem) {
    setError(null);
    setNotice(null);
    try {
      await checkInReservation(item.ma_dat_ban);
      setNotice(`Khách ${item.ten_kh} đã nhận bàn ${item.so_ban} → Bàn chuyển Đang phục vụ.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể xác nhận nhận bàn.");
    }
  }

  async function handleCancel(item: ReservationItem) {
    setError(null);
    setNotice(null);
    try {
      await cancelReservation(item.ma_dat_ban);
      setNotice(`Đã hủy phiếu đặt bàn ${item.so_ban} của khách ${item.ten_kh}.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể hủy phiếu đặt bàn.");
    }
  }

  async function handleExpireOverdue() {
    setError(null);
    setNotice(null);
    try {
      const res = await expireOverdueReservations();
      setNotice(res.message);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể quét phiếu quá giờ.");
    }
  }

  return (
    <div className="enter-once space-y-8">
      <div className="flex flex-col justify-between gap-4 border-b border-black/12 pb-6 sm:flex-row sm:items-end">
        <div>
          <p className="font-mono text-[13px] text-[#595959]">Module 1 · UC03 · Quy tắc giữ bàn 15 phút</p>
          <h1 className="mt-1 text-3xl font-medium tracking-[-0.03em]">Quản lý đặt bàn trước</h1>
        </div>
        <button
          type="button"
          onClick={() => void handleExpireOverdue()}
          className="inline-flex h-11 items-center gap-2 rounded-lg border border-black/24 bg-white px-4 text-sm font-medium hover:bg-[#f2f2f2]"
        >
          <Clock className="h-4 w-4 text-[#d92b21]" />
          Quét đơn quá giờ 15 phút
        </button>
      </div>

      {error && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#b42318]/25 bg-[#fef3f2] px-4 py-3 text-sm text-[#b42318]">
          <span>{error}</span>
          <Link href="/login" className="font-medium underline">
            Đăng nhập lại
          </Link>
        </div>
      )}
      {notice && (
        <div className="rounded-lg border border-[#136f3a]/25 bg-[#eef8f2] px-4 py-3 text-sm text-[#136f3a]">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
        {/* Form tạo phiếu đặt bàn (4/12) */}
        <section className="rounded-2xl border border-black/12 bg-[#f2f2f2] p-6 lg:col-span-4">
          <h2 className="text-lg font-semibold tracking-tight">Tạo phiếu đặt bàn mới</h2>
          <p className="mt-1 text-sm text-[#595959]">
            Kiểm tra trùng bàn trong khung ±2 giờ và sức chứa tối đa của bàn.
          </p>

          <form onSubmit={handleCreate} className="mt-5 space-y-4">
            <div>
              <label htmlFor="res-table" className="mb-1 block text-sm font-medium">
                Chọn bàn
              </label>
              <select
                id="res-table"
                value={maBan}
                onChange={(e) => setMaBan(e.target.value)}
                required
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              >
                {tables.map((t) => (
                  <option key={t.ma_ban} value={t.ma_ban}>
                    {t.so_ban} ({t.ten_khu_vuc} · {t.suc_chua} chỗ · {t.trang_thai})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="res-name" className="mb-1 block text-sm font-medium">
                Tên khách hàng
              </label>
              <input
                id="res-name"
                required
                value={tenKh}
                onChange={(e) => setTenKh(e.target.value)}
                placeholder="Ví dụ: Anh Hùng (Nhóm ĐHBK)"
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>

            <div>
              <label htmlFor="res-phone" className="mb-1 block text-sm font-medium">
                Số điện thoại liên hệ
              </label>
              <input
                id="res-phone"
                type="tel"
                required
                value={sdt}
                onChange={(e) => setSdt(e.target.value)}
                placeholder="Ví dụ: 0912345678"
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="sm:col-span-2">
                <label htmlFor="res-time" className="mb-1 block text-sm font-medium">
                  Giờ khách đến
                </label>
                <input
                  id="res-time"
                  type="datetime-local"
                  required
                  value={arrivalLocal}
                  onChange={(e) => setArrivalLocal(e.target.value)}
                  className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-sm"
                />
              </div>
              <div>
                <label htmlFor="res-guests" className="mb-1 block text-sm font-medium">
                  Số khách
                </label>
                <input
                  id="res-guests"
                  type="number"
                  min={1}
                  max={50}
                  required
                  value={soKhach}
                  onChange={(e) => setSoKhach(e.target.value)}
                  className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
                />
              </div>
            </div>

            <div>
              <label htmlFor="res-note" className="mb-1 block text-sm font-medium">
                Ghi chú
              </label>
              <input
                id="res-note"
                value={ghiChu}
                onChange={(e) => setGhiChu(e.target.value)}
                placeholder="Bình bia ướp lạnh, ngồi gần quạt..."
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>

            <button
              type="submit"
              disabled={submitting || !maBan}
              className="h-12 w-full rounded-lg bg-[#d92b21] px-4 text-base font-medium text-white hover:bg-[#b82219] disabled:opacity-60"
            >
              {submitting ? "Đang lưu..." : "Xác nhận giữ bàn"}
            </button>
          </form>
        </section>

        {/* Danh sách đặt bàn (8/12) */}
        <section className="space-y-4 lg:col-span-8">
          <div className="flex flex-wrap gap-2">
            {(["ALL", "CHO_DEN", "DA_NHAN_BAN", "QUA_GIO", "DA_HUY"] as const).map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`min-h-[44px] rounded-lg px-3.5 text-sm font-medium ${
                  statusFilter === st
                    ? "bg-[#0a0a0a] text-white"
                    : "bg-[#f2f2f2] text-[#0a0a0a] hover:bg-black/10"
                }`}
              >
                {st === "ALL" ? "Tất cả" : RES_STATUS_LABELS[st].label}
              </button>
            ))}
          </div>

          {loading ? (
            <p className="text-sm text-[#595959]">Đang tải lịch đặt bàn...</p>
          ) : reservations.length === 0 ? (
            <p className="rounded-xl border border-black/12 bg-[#f2f2f2] p-6 text-sm text-[#595959]">
              Không có phiếu đặt bàn nào khớp bộ lọc.
            </p>
          ) : (
            <div className="divide-y divide-black/12 rounded-xl border border-black/12 bg-white">
              {reservations.map((item) => {
                const badge = RES_STATUS_LABELS[item.trang_thai];
                return (
                  <div
                    key={item.ma_dat_ban}
                    className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="font-mono text-base font-semibold">{item.so_ban}</span>
                        <span className="text-sm text-[#595959]">({item.ten_khu_vuc})</span>
                        <span className={`rounded-md border px-2 py-0.5 text-xs font-medium ${badge.style}`}>
                          {badge.label}
                        </span>
                        {item.qua_gio_15p && (
                          <span className="inline-flex items-center gap-1 rounded-md border border-[#b42318]/30 bg-[#fef3f2] px-2 py-0.5 text-xs font-medium text-[#b42318]">
                            <AlertTriangle className="h-3.5 w-3.5" />
                            Quá 15 phút chưa đến
                          </span>
                        )}
                      </div>
                      <p className="text-base font-medium">
                        {item.ten_kh} · <span className="font-mono text-sm text-[#595959]">{item.so_dien_thoai}</span>
                      </p>
                      <p className="text-sm text-[#595959]">
                        Hẹn lúc{" "}
                        <strong className="font-medium text-[#0a0a0a]">
                          {new Date(item.thoi_gian_den).toLocaleString("vi-VN")}
                        </strong>{" "}
                        · {item.so_khach} khách
                        {item.ghi_chu ? ` · "${item.ghi_chu}"` : ""}
                      </p>
                    </div>

                    {item.trang_thai === "CHO_DEN" && (
                      <div className="flex shrink-0 flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => void handleCheckIn(item)}
                          className="inline-flex min-h-[44px] items-center gap-1.5 whitespace-nowrap rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219]"
                        >
                          <CheckCircle2 className="h-4 w-4" />
                          Nhận bàn
                        </button>
                        <button
                          type="button"
                          onClick={() => void handleCancel(item)}
                          className="inline-flex min-h-[44px] items-center gap-1.5 whitespace-nowrap rounded-lg border border-black/24 px-3.5 text-sm font-medium hover:bg-[#f2f2f2]"
                        >
                          <XCircle className="h-4 w-4" />
                          Hủy
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
