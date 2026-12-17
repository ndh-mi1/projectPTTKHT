"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Beer,
  CheckCircle2,
  Clock,
  Flame,
  LogIn,
  RefreshCw,
} from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import { useStoredUser } from "@/lib/auth";
import {
  fetchKdsTickets,
  updateKdsTicketStatus,
  type KdsStatus,
  type KdsTicket,
  type StationType,
} from "@/lib/m3Api";
import { getSupabaseClient } from "@/lib/supabase";

const STATUS_BADGE: Record<KdsStatus, { label: string; cls: string }> = {
  CHO_CHE_BIEN: {
    label: "Chờ chế biến",
    cls: "border-[#9a5200]/30 bg-[#fff8eb] text-[#9a5200]",
  },
  DANG_LAM: {
    label: "Đang làm",
    cls: "border-[#d92b21]/30 bg-[#fef3f2] text-[#d92b21]",
  },
  DA_RA_MON: {
    label: "Đã ra món",
    cls: "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]",
  },
  DA_HUY: {
    label: "Đã hủy",
    cls: "border-black/20 bg-[#f2f2f2] text-[#595959]",
  },
  HET_MON: {
    label: "Hết món",
    cls: "border-[#b42318]/30 bg-[#fef3f2] text-[#b42318]",
  },
};

function elapsedMinutes(iso: string | null): number {
  if (!iso) return 0;
  const diff = Date.now() - new Date(iso).getTime();
  return Math.max(0, Math.floor(diff / 60000));
}

export default function KdsPage() {
  const user = useStoredUser();
  const canOperateKds =
    user?.vai_tro === "BEP_QUAY_BIA" || user?.vai_tro === "QUAN_LY";

  const [tickets, setTickets] = useState<KdsTicket[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [activeStation, setActiveStation] = useState<StationType | "BOTH">("BOTH");
  const [includeCompleted, setIncludeCompleted] = useState(false);
  const [busyTicketId, setBusyTicketId] = useState<string | null>(null);
  const [realtimeLive, setRealtimeLive] = useState(false);

  const loadTickets = useCallback(async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    try {
      setError(null);
      const data = await fetchKdsTickets({ include_completed: includeCompleted });
      setTickets(data);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Không tải được hàng đợi KDS."
      );
    } finally {
      setLoading(false);
    }
  }, [user, includeCompleted]);

  useEffect(() => {
    void loadTickets();
  }, [loadTickets]);

  // Supabase Realtime + fallback polling 8 giây để Quầy bia & Bếp không bao giờ trễ đơn
  useEffect(() => {
    if (!user) return;
    const interval = setInterval(() => {
      void loadTickets();
    }, 8000);

    const supabase = getSupabaseClient();
    if (!supabase) {
      return () => clearInterval(interval);
    }

    const channel = supabase
      .channel("m3-kds-live")
      .on(
        "postgres_changes",
        { event: "*", schema: "public", table: "phieu_che_bien" },
        () => {
          void loadTickets();
        }
      )
      .on(
        "postgres_changes",
        { event: "UPDATE", schema: "public", table: "mon_an" },
        () => {
          void loadTickets();
        }
      )
      .subscribe((status) => {
        setRealtimeLive(status === "SUBSCRIBED");
      });

    return () => {
      clearInterval(interval);
      void supabase.removeChannel(channel);
    };
  }, [user, loadTickets]);

  const beerTickets = useMemo(
    () => tickets.filter((t) => t.tram_che_bien === "QUAY_BIA"),
    [tickets]
  );
  const kitchenTickets = useMemo(
    () => tickets.filter((t) => t.tram_che_bien === "BEP_NONG"),
    [tickets]
  );

  async function handleStatusChange(ticket: KdsTicket, nextStatus: KdsStatus) {
    if (!canOperateKds) return;
    setBusyTicketId(ticket.ma_phieu);
    setError(null);
    setNotice(null);
    try {
      const updated = await updateKdsTicketStatus(ticket.ma_phieu, nextStatus);
      setNotice(
        `Bàn ${updated.so_ban} · ${updated.ten_mon}: ${STATUS_BADGE[updated.trang_thai].label}.`
      );
      await loadTickets();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Không cập nhật được trạng thái phiếu."
      );
    } finally {
      setBusyTicketId(null);
    }
  }

  if (!user) {
    return (
      <div className="rounded-xl border border-black/12 bg-white p-8">
        <p className="font-mono text-xs uppercase tracking-wider text-[#595959]">
          Module 3 · Màn hình KDS Bếp nóng &amp; Quầy bia
        </p>
        <h1 className="mt-2 text-2xl font-semibold text-[#0a0a0a]">
          Vui lòng đăng nhập ca làm việc
        </h1>
        <p className="mt-2 text-sm text-[#595959]">
          Nhân viên Quầy bia, Bếp hoặc Quản lý đăng nhập để nhận phiếu và cập nhật tiến độ chế biến.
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

  function renderStationColumn(
    station: StationType,
    title: string,
    subtitle: string,
    list: KdsTicket[]
  ) {
    const isBeer = station === "QUAY_BIA";
    const pendingCount = list.filter(
      (t) => t.trang_thai === "CHO_CHE_BIEN" || t.trang_thai === "DANG_LAM"
    ).length;

    return (
      <section className="rounded-2xl border border-black/12 bg-[#f2f2f2]/45 p-4">
        <div className="mb-4 flex items-center justify-between border-b border-black/10 pb-3">
          <div className="flex items-center gap-2.5">
            <div
              className={`flex h-9 w-9 items-center justify-center rounded-lg ${
                isBeer ? "bg-[#fff8eb] text-[#9a5200]" : "bg-[#fef3f2] text-[#d92b21]"
              }`}
            >
              {isBeer ? <Beer className="h-5 w-5" /> : <Flame className="h-5 w-5" />}
            </div>
            <div>
              <h2 className="text-base font-semibold text-[#0a0a0a]">{title}</h2>
              <p className="text-xs text-[#595959]">{subtitle}</p>
            </div>
          </div>
          <span className="rounded-full bg-[#0a0a0a] px-2.5 py-1 font-mono text-xs font-semibold text-white">
            {pendingCount} đang chờ
          </span>
        </div>

        {loading ? (
          <p className="py-8 text-center text-sm text-[#595959]">Đang tải phiếu...</p>
        ) : list.length === 0 ? (
          <div className="rounded-xl border border-dashed border-black/15 bg-white p-8 text-center text-sm text-[#595959]">
            Hiện không có phiếu nào tại trạm này.
          </div>
        ) : (
          <div className="space-y-3">
            {list.map((ticket) => {
              const badge = STATUS_BADGE[ticket.trang_thai];
              const mins = elapsedMinutes(ticket.thoi_gian_tao);
              const isBusy = busyTicketId === ticket.ma_phieu;
              const isPending = ticket.trang_thai === "CHO_CHE_BIEN";
              const isCooking = ticket.trang_thai === "DANG_LAM";

              return (
                <article
                  key={ticket.ma_phieu}
                  className="rounded-xl border border-black/12 bg-white p-4 shadow-2xs"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-[#0a0a0a] px-2 py-0.5 font-mono text-xs font-semibold text-white">
                        Bàn {ticket.so_ban}
                      </span>
                      <span className="rounded-md border border-black/15 bg-[#f2f2f2] px-2 py-0.5 font-mono text-xs text-[#0a0a0a]">
                        Đợt {ticket.dot_goi}
                      </span>
                      <span className="inline-flex items-center gap-1 font-mono text-xs text-[#595959]">
                        <Clock className="h-3.5 w-3.5" />
                        {mins} phút
                      </span>
                    </div>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${badge.cls}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  <div className="mt-3 flex items-baseline justify-between gap-2">
                    <p className="text-base font-semibold text-[#0a0a0a]">
                      {ticket.ten_mon}
                    </p>
                    <p className="font-mono text-base font-bold text-[#d92b21]">
                      × {ticket.so_luong} {ticket.don_vi_tinh}
                    </p>
                  </div>

                  {ticket.ghi_chu && (
                    <div className="mt-2 rounded-lg border border-[#9a5200]/25 bg-[#fff8eb] px-3 py-2 text-xs font-medium text-[#9a5200]">
                      Ghi chú: {ticket.ghi_chu}
                    </div>
                  )}

                  {ticket.mon_da_het && isPending && (
                    <div className="mt-2 flex items-start gap-2 rounded-lg border border-[#b42318]/30 bg-[#fef3f2] px-3 py-2 text-xs text-[#b42318]">
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        Món này đã báo hết trên thực đơn — kiểm tra đủ nguyên liệu làm nốt hay bấm Báo hết.
                      </span>
                    </div>
                  )}

                  {canOperateKds && (isPending || isCooking) && (
                    <div className="mt-3 flex flex-wrap gap-2 border-t border-black/8 pt-3">
                      {isBeer && isPending && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleStatusChange(ticket, "DA_RA_MON")}
                          className="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#136f3a] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#0f582e]"
                        >
                          <CheckCircle2 className="h-4 w-4" />
                          Ra món ngay (1 chạm)
                        </button>
                      )}

                      {isPending && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleStatusChange(ticket, "DANG_LAM")}
                          className={`inline-flex min-h-[38px] items-center justify-center rounded-lg px-3 py-1.5 text-xs font-semibold ${
                            isBeer
                              ? "border border-black/20 bg-white text-[#0a0a0a] hover:bg-[#f2f2f2]"
                              : "flex-1 bg-[#d92b21] text-white hover:bg-[#b82219]"
                          }`}
                        >
                          {isBeer ? "Đang rót" : "Nhận nấu"}
                        </button>
                      )}

                      {isCooking && (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => void handleStatusChange(ticket, "DA_RA_MON")}
                          className="inline-flex min-h-[38px] flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#136f3a] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#0f582e]"
                        >
                          <CheckCircle2 className="h-4 w-4" />
                          Đã ra món
                        </button>
                      )}

                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() => void handleStatusChange(ticket, "HET_MON")}
                        className="inline-flex min-h-[38px] items-center justify-center rounded-lg border border-[#b42318]/30 bg-white px-3 py-1.5 text-xs font-medium text-[#b42318] hover:bg-[#fef3f2]"
                      >
                        Báo hết món
                      </button>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </section>
    );
  }

  return (
    <div className="space-y-6 enter-once">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-black/12 pb-5">
        <div>
          <p className="font-mono text-xs uppercase tracking-wider text-[#595959]">
            Module 3 · Gói C · KDS Tách 2 Trạm
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[#0a0a0a]">
            Điều phối Quầy Rót Bia &amp; Bếp Nóng
          </h1>
          <p className="mt-1 text-sm text-[#595959]">
            Quầy bia độc lập 1 chạm để không trôi đơn đồ uống; Bếp nóng theo dõi ghi chú món và trạng thái nấu.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-black/15 bg-[#f2f2f2] px-3 py-1.5 font-mono text-xs text-[#595959]">
            <span
              className={`h-2 w-2 rounded-full ${
                realtimeLive ? "bg-[#136f3a]" : "bg-[#9a5200]"
              }`}
            />
            {realtimeLive ? "Realtime Supabase" : "Polling 8s"}
          </span>

          <button
            type="button"
            onClick={() => setIncludeCompleted((v) => !v)}
            className={`min-h-[40px] rounded-lg border px-3 py-1.5 text-xs font-medium ${
              includeCompleted
                ? "border-[#0a0a0a] bg-[#0a0a0a] text-white"
                : "border-black/20 bg-white text-[#0a0a0a] hover:bg-[#f2f2f2]"
            }`}
          >
            {includeCompleted ? "Đang hiện cả phiếu xong" : "Chỉ hiện phiếu chờ/đang làm"}
          </button>

          <button
            type="button"
            onClick={() => void loadTickets()}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-black/20 bg-white px-3.5 py-1.5 text-sm font-medium text-[#0a0a0a] hover:bg-[#f2f2f2]"
          >
            <RefreshCw className="h-4 w-4" />
            Làm mới
          </button>
        </div>
      </div>

      {/* Station view switcher */}
      <div className="inline-flex rounded-lg border border-black/15 bg-[#f2f2f2] p-1">
        {(
          [
            { key: "BOTH", label: "Xem song song 2 trạm" },
            { key: "QUAY_BIA", label: `Quầy bia (${beerTickets.length})` },
            { key: "BEP_NONG", label: `Bếp nóng (${kitchenTickets.length})` },
          ] as const
        ).map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveStation(tab.key)}
            className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
              activeStation === tab.key
                ? "bg-white text-[#0a0a0a] shadow-xs"
                : "text-[#595959] hover:text-[#0a0a0a]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {!canOperateKds && (
        <div className="rounded-xl border border-black/12 bg-[#f2f2f2] px-4 py-3 text-xs text-[#595959]">
          Chế độ chỉ xem: chỉ vai trò <strong>Bếp / Quầy bia</strong> hoặc{" "}
          <strong>Quản lý</strong> mới được cập nhật tiến độ chế biến trên màn hình KDS.
        </div>
      )}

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

      <div
        className={`grid gap-6 ${
          activeStation === "BOTH" ? "lg:grid-cols-2" : "grid-cols-1"
        }`}
      >
        {(activeStation === "BOTH" || activeStation === "QUAY_BIA") &&
          renderStationColumn(
            "QUAY_BIA",
            "Quầy Rót Bia (QUAY_BIA)",
            "Luồng nhanh 1 chạm · Bia hơi, bia chai & đồ uống",
            beerTickets
          )}

        {(activeStation === "BOTH" || activeStation === "BEP_NONG") &&
          renderStationColumn(
            "BEP_NONG",
            "Bếp Nóng (BEP_NONG)",
            "Theo dõi ghi chú chế biến · Nhận nấu → Đã ra món",
            kitchenTickets
          )}
      </div>
    </div>
  );
}
