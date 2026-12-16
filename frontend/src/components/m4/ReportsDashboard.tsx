"use client";

import { useCallback, useState } from "react";
import { CalendarRange, RefreshCw } from "lucide-react";
import { m4Api, query } from "@/lib/m4/api";
import type { Report, RevenuePoint, ShareStat } from "@/lib/m4/types";
import { Alert, Header, Kpis, Loading, methodLabel, vnd } from "./shared";
import { useM4Resource } from "./useM4Resource";

const COLORS = ["#267853", "#e2b75b"];
const categoryLabel = (key: string) => key === "QUAY_BIA" ? "Bia / đồ uống" : "Đồ ăn / đồ nhắm";

export default function ReportsDashboard() {
  return <div className="m4" lang="vi"><Header report /><ReportContent /></div>;
}

function ReportContent() {
  const [filters, setFilters] = useState({ tu_ngay: "", den_ngay: "", nhom: "ngay" });
  const [applied, setApplied] = useState(filters);
  const [ranking, setRanking] = useState<"quantity" | "revenue">("quantity");
  const loader = useCallback((signal: AbortSignal) => m4Api<Report>(`/reports/summary?${query({ ...applied, nhom: applied.nhom === "ca" ? "ngay" : applied.nhom })}`, { signal }), [applied]);
  const { data: report, loading, error, refresh } = useM4Resource(loader);
  const timeRows = report ? applied.nhom === "ca" ? report.theo_ca : report.theo_thoi_gian : [];
  const top = report ? ranking === "quantity" ? report.top_so_luong : report.top_doanh_thu : [];

  return <>
    <section className="m4-panel" style={{ marginBottom: 20 }}><form className="m4-filter" style={{ marginBottom: 0 }} onSubmit={e => { e.preventDefault(); setApplied({ ...filters }); }}>
      <label className="m4-field">Từ ngày<input type="date" value={filters.tu_ngay} onChange={e => setFilters({ ...filters, tu_ngay: e.target.value })} /></label>
      <label className="m4-field">Đến ngày<input type="date" value={filters.den_ngay} onChange={e => setFilters({ ...filters, den_ngay: e.target.value })} /></label>
      <label className="m4-field">Doanh thu theo<select value={filters.nhom} onChange={e => setFilters({ ...filters, nhom: e.target.value })}><option value="ngay">Ngày</option><option value="thang">Tháng</option><option value="ca">Ca làm việc</option></select></label>
      <button className="m4-btn primary" disabled={loading}><CalendarRange size={16} /> Áp dụng</button>
      <button type="button" className="m4-btn" aria-label="Làm mới báo cáo" disabled={loading} onClick={refresh}><RefreshCw size={16} /></button>
    </form></section>
    {error && <Alert>{error}</Alert>}
    {loading ? <Loading /> : report && <>
      <p className="m4-muted" style={{ marginBottom: 12 }}>Khoảng báo cáo: {report.tu_ngay} — {report.den_ngay} · Múi giờ Việt Nam · Chỉ hóa đơn đã thanh toán</p>
      <Kpis values={[{ label: "Tổng thu (bao gồm VAT)", value: vnd(report.tong_doanh_thu) }, { label: "Số hóa đơn", value: String(report.so_hoa_don) }, { label: "Trung bình mỗi hóa đơn", value: vnd(report.trung_binh_hoa_don) }, { label: "Tổng giảm giá", value: vnd(report.tong_giam_gia) }]} />
      {!report.so_hoa_don && <div className="m4-panel m4-empty" style={{ marginBottom: 18 }}>Chưa có hóa đơn đã thanh toán trong khoảng thời gian này.</div>}
      <div className="m4-charts"><section className="m4-panel"><div className="m4-panel-head"><div><h2>Doanh thu theo {applied.nhom === "ca" ? "ca" : applied.nhom === "thang" ? "tháng" : "ngày"}</h2><p className="m4-muted">Số tiền đã thu bao gồm VAT · Đơn vị VND</p></div><span className="m4-badge">{vnd(report.tong_doanh_thu)}</span></div>
        <TimeChart rows={timeRows} group={applied.nhom} />
      </section><section className="m4-panel"><h2>Cơ cấu nhóm món</h2><p className="m4-muted" style={{ marginTop: 5 }}>Tiền món trước giảm giá và VAT</p><Donut values={report.theo_nhom_mon} />
        <p className="m4-muted">Phân nhóm theo bộ phận QUAY_BIA / BEP_NONG được chụp trong hóa đơn. Không tính món hủy.</p>
      </section></div>
      <div className="m4-charts"><section className="m4-panel"><div className="m4-panel-head"><h2>Top 10 món bán chạy</h2><div className="m4-actions"><button className={`m4-btn${ranking === "quantity" ? " primary" : ""}`} onClick={() => setRanking("quantity")}>Số lượng</button><button className={`m4-btn${ranking === "revenue" ? " primary" : ""}`} onClick={() => setRanking("revenue")}>Doanh thu</button></div></div>
        <p className="m4-muted">Doanh thu món tính theo giá gọi món, trước giảm giá và VAT.</p>
        {top.map((row, index) => <Bar key={row.ma_mon} label={`${index + 1}. ${row.ten_mon}`} value={ranking === "quantity" ? row.so_luong : row.doanh_thu} max={Math.max(1, ...top.map(r => ranking === "quantity" ? r.so_luong : r.doanh_thu))} text={ranking === "quantity" ? `${row.so_luong} phần / cốc` : vnd(row.doanh_thu)} />)}
        {!top.length && <p className="m4-empty">Chưa có dữ liệu món bán.</p>}
      </section><section className="m4-panel"><h2>Phương thức thanh toán</h2><p className="m4-muted" style={{ marginTop: 5 }}>Tổng tiền đã thu bao gồm VAT</p>
        {report.theo_phuong_thuc.map(row => <div key={row.nhan} style={{ marginTop: 24 }}><div className="m4-panel-head" style={{ marginBottom: 8 }}><span>{methodLabel(row.nhan)}</span><strong>{row.ty_le}%</strong></div><div className="m4-bar-track"><div className="m4-bar-fill" style={{ width: `${row.ty_le}%`, background: row.nhan === "TIEN_MAT" ? COLORS[1] : COLORS[0] }} /></div><p style={{ marginTop: 8, fontWeight: 650 }}>{vnd(row.gia_tri)}</p></div>)}
      </section></div>
      <section className="m4-panel"><div className="m4-panel-head"><h2>Đối chiếu doanh thu</h2><span className="m4-muted">Giảm giá trước VAT · Làm tròn đến đồng</span></div>
        <dl className="m4-facts"><div><dt>Tiền món trước giảm giá</dt><dd>{vnd(report.truoc_giam_gia)}</dd></div><div><dt>Doanh thu sau giảm giá, chưa VAT</dt><dd>{vnd(report.sau_giam_gia)}</dd></div><div><dt>VAT đã thu</dt><dd>{vnd(report.tong_vat)}</dd></div><div><dt>Tổng thu có VAT</dt><dd>{vnd(report.tong_doanh_thu)}</dd></div></dl>
        <details style={{ marginTop: 24 }}><summary style={{ cursor: "pointer" }}>Xem bảng số liệu theo {applied.nhom === "ca" ? "ca" : applied.nhom === "thang" ? "tháng" : "ngày"}</summary>
          <div className="m4-table-wrap"><table className="m4-table"><thead><tr><th>Kỳ</th><th className="right">Hóa đơn</th><th className="right">Trước giảm</th><th className="right">Sau giảm</th><th className="right">VAT</th><th className="right">Tổng thu</th></tr></thead><tbody>{timeRows.map(row => <tr key={row.nhan}><td>{row.nhan}</td><td className="right">{row.so_hoa_don}</td><td className="right">{vnd(row.truoc_giam_gia)}</td><td className="right">{vnd(row.sau_giam_gia)}</td><td className="right">{vnd(row.tien_vat)}</td><td className="right">{vnd(row.doanh_thu)}</td></tr>)}</tbody></table></div>
        </details>
      </section>
    </>}
  </>;
}

function TimeChart({ rows, group }: { rows: RevenuePoint[]; group: string }) {
  const max = Math.max(1, ...rows.map(r => r.doanh_thu));
  return <div className="m4-chart-scroll" aria-label="Biểu đồ doanh thu"><div className="m4-time-chart" style={{ minWidth: Math.max(500, rows.length * 22) }}>
    {rows.map((row, index) => <div className="m4-time-column" key={row.nhan} tabIndex={0} aria-label={`${row.nhan}: ${vnd(row.doanh_thu)}, ${row.so_hoa_don} hóa đơn`} title={`${row.nhan}\n${vnd(row.doanh_thu)} · ${row.so_hoa_don} hóa đơn`}>
      <div style={{ height: `${row.doanh_thu / max * 100}%`, minHeight: row.doanh_thu ? 3 : 0, background: index === rows.length - 1 ? "#dfb14f" : undefined }} />
      {(rows.length <= 12 || index % Math.ceil(rows.length / 8) === 0 || index === rows.length - 1) && <span>{group === "ca" ? row.nhan.slice(0, 5) : group === "thang" ? row.nhan.slice(2) : row.nhan.slice(5).split("-").reverse().join("/")}</span>}
    </div>)}
  </div>{!rows.length && <p className="m4-empty">Chưa có dữ liệu theo ca.</p>}</div>;
}

function Donut({ values }: { values: ShareStat[] }) {
  const total = values.reduce((sum, value) => sum + value.gia_tri, 0);
  const split = total ? (values[0]?.gia_tri ?? 0) / total * 100 : 0;
  return <div className="m4-donut-layout"><div className="m4-donut" role="img" aria-label={total ? values.map(v => `${categoryLabel(v.nhan)} ${v.ty_le}%`).join(", ") : "Chưa có doanh thu nhóm món"} style={{ background: total ? `conic-gradient(${COLORS[0]} 0% ${split}%, ${COLORS[1]} ${split}% 100%)` : "#e9eeea" }} />
    <div className="m4-legend">{values.map((value, index) => <div key={value.nhan}><p><i className="m4-legend-dot" style={{ background: COLORS[index] }} />{categoryLabel(value.nhan)}</p><strong>{value.ty_le}%</strong> · {vnd(value.gia_tri)}</div>)}</div>
  </div>;
}

function Bar({ label, value, max, text }: { label: string; value: number; max: number; text: string }) {
  return <div className="m4-bar-row"><span>{label}</span><div className="m4-bar-track"><div className="m4-bar-fill" style={{ width: `${value / max * 100}%` }} /></div><strong style={{ textAlign: "right" }}>{text}</strong></div>;
}
