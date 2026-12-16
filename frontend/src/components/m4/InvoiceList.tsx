"use client";

import { useCallback, useState } from "react";
import { Eye, Search } from "lucide-react";
import { errorMessage, m4Api, query } from "@/lib/m4/api";
import type { Invoice } from "@/lib/m4/types";
import { Alert, Loading, dateTime, methodLabel, vnd, type ReceiptData } from "./shared";
import { useM4Resource } from "./useM4Resource";

const PAGE_SIZE = 10;

export function InvoiceList({ onReceipt }: { onReceipt: (data: ReceiptData) => void }) {
  const [opening, setOpening] = useState("");
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({ q: "", tu_ngay: "", den_ngay: "", phuong_thuc: "" });
  const [applied, setApplied] = useState(filters);
  const loader = useCallback((signal: AbortSignal) => m4Api<Invoice[]>(`/billing/invoices?${query(applied)}`, { signal }), [applied]);
  const { data, loading, error: loadError } = useM4Resource(loader);
  const rows = data ?? [];

  async function open(id: string) {
    setOpening(id); setError("");
    try { const invoice = await m4Api<Invoice>(`/billing/invoices/${id}`); onReceipt({ order: invoice.don, quote: invoice.tam_tinh, invoice }); }
    catch (e) { setError(errorMessage(e)); }
    finally { setOpening(""); }
  }

  return <section className="m4-panel">
    <div className="m4-panel-head"><div><h2>Lịch sử hóa đơn</h2><p className="m4-muted">Tra cứu và in lại hóa đơn thanh toán.</p></div><span className="m4-badge">{rows.length} hóa đơn</span></div>
    <form className="m4-filter" onSubmit={e => { e.preventDefault(); setError(""); setPage(1); setApplied({ ...filters }); }}>
      <label className="m4-field">Mã hóa đơn / bàn<input value={filters.q} placeholder="Tìm theo mã hoặc B01…" onChange={e => setFilters({ ...filters, q: e.target.value })} /></label>
      <label className="m4-field">Từ ngày<input type="date" value={filters.tu_ngay} onChange={e => setFilters({ ...filters, tu_ngay: e.target.value })} /></label>
      <label className="m4-field">Đến ngày<input type="date" value={filters.den_ngay} onChange={e => setFilters({ ...filters, den_ngay: e.target.value })} /></label>
      <label className="m4-field">Phương thức<select value={filters.phuong_thuc} onChange={e => setFilters({ ...filters, phuong_thuc: e.target.value })}><option value="">Tất cả</option><option value="TIEN_MAT">Tiền mặt</option><option value="CHUYEN_KHOAN_QR">QR giả lập</option></select></label>
      <button className="m4-btn primary" disabled={loading}><Search size={15} /> Tìm kiếm</button>
    </form>
    {(error || loadError) && <Alert>{error || loadError}</Alert>}
    {loading ? <Loading /> : <>
      <div className="m4-table-wrap"><table className="m4-table"><thead><tr><th>Mã hóa đơn</th><th>Bàn</th><th>Thời gian</th><th>Phương thức</th><th className="right">Giảm giá</th><th className="right">Thanh toán</th><th>Thao tác</th></tr></thead>
        <tbody>{rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map(invoice => <tr key={invoice.ma_hoa_don}>
          <td style={{ maxWidth: 220, overflowWrap: "anywhere" }}><strong>{invoice.so_hoa_don}</strong><p className="m4-muted">{invoice.ten_thu_ngan}</p></td><td>{invoice.don.so_ban}</td><td>{dateTime(invoice.thoi_gian)}</td>
          <td><span className={`m4-badge${invoice.phuong_thuc === "TIEN_MAT" ? " amber" : ""}`}>{methodLabel(invoice.phuong_thuc)}</span></td>
          <td className="right">{vnd(invoice.tam_tinh.tien_giam)}</td><td className="right"><strong>{vnd(invoice.tam_tinh.tong_thanh_toan)}</strong></td>
          <td><button className="m4-btn" disabled={opening !== ""} onClick={() => void open(invoice.ma_hoa_don)}><Eye size={14} />{opening === invoice.ma_hoa_don ? "Đang mở…" : "Xem / In"}</button></td>
        </tr>)}</tbody></table></div>
      {!rows.length && <div className="m4-empty">Không có hóa đơn phù hợp với bộ lọc.</div>}
      {!!rows.length && <div className="m4-panel-head" style={{ marginTop: 20, marginBottom: 0 }}><p className="m4-muted">Trang {page} / {Math.ceil(rows.length / PAGE_SIZE)}</p><div className="m4-actions"><button className="m4-btn" disabled={page === 1} onClick={() => setPage(p => p - 1)}>Trước</button><button className="m4-btn" disabled={page * PAGE_SIZE >= rows.length} onClick={() => setPage(p => p + 1)}>Sau</button></div></div>}
    </>}
  </section>;
}
