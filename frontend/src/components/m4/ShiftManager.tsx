"use client";

import { useCallback, useState } from "react";
import { Clock3, LockKeyhole, Play, RefreshCw } from "lucide-react";
import { errorMessage, m4Api, post } from "@/lib/m4/api";
import type { ShiftSummary } from "@/lib/m4/types";
import { Alert, Kpis, Loading, Modal, dateTime, vnd } from "./shared";
import { useM4Resource } from "./useM4Resource";

export function ShiftManager() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [opening, setOpening] = useState("0");
  const [actual, setActual] = useState("");
  const [note, setNote] = useState("");
  const [confirm, setConfirm] = useState(false);
  const [detail, setDetail] = useState<ShiftSummary | null>(null);
  const loader = useCallback((signal: AbortSignal) => Promise.all([
    m4Api<ShiftSummary | null>("/billing/shifts/current", { signal }), m4Api<ShiftSummary[]>("/billing/shifts", { signal }),
  ]), []);
  const { data, loading, error: loadError, refresh } = useM4Resource(loader);
  const current = data?.[0] ?? null;
  const history = data?.[1] ?? [];

  const validMoney = (value: string) => value !== "" && Number.isSafeInteger(Number(value)) && Number(value) >= 0 && Number(value) <= 1e12;

  async function openShift() {
    if (!validMoney(opening)) return;
    setBusy(true); setError(""); setNotice("");
    try { await m4Api<ShiftSummary>("/billing/shifts", post({ tien_dau_ca: Number(opening) })); setNotice("Đã mở ca làm việc thành công."); refresh(); }
    catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }

  async function closeShift() {
    if (!current || !validMoney(actual)) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const closed = await m4Api<ShiftSummary>(`/billing/shifts/${current.ca.ma_ca}/close`, post({ tien_thuc_te: Number(actual), ghi_chu: note }));
      setConfirm(false); setActual(""); setNote(""); setNotice(`Đã chốt ca. Chênh lệch tiền mặt: ${vnd(closed.chenh_lech ?? 0)}.`); refresh();
    } catch (e) { setConfirm(false); setError(errorMessage(e)); }
    finally { setBusy(false); }
  }

  return <>
    <div className="m4-panel-head"><div><h2>Quản lý ca làm việc</h2><p className="m4-muted">Tiền mặt dự kiến = tiền đầu ca + doanh thu tiền mặt sau trả tiền thừa.</p></div><button className="m4-btn" disabled={loading || busy} onClick={() => { setError(""); refresh(); }}><RefreshCw size={14} /> Làm mới</button></div>
    {(error || loadError) && <Alert>{error || loadError}</Alert>}{notice && <Alert success>{notice}</Alert>}
    {loading ? <Loading /> : <>
      {current ? <>
        <Kpis values={[{ label: "Tổng thu trong ca (gồm VAT)", value: vnd(current.doanh_thu) }, { label: "Doanh thu tiền mặt", value: vnd(current.tien_mat) }, { label: "Doanh thu QR giả lập", value: vnd(current.chuyen_khoan) }, { label: "Số hóa đơn", value: String(current.so_hoa_don) }]} />
        <div className="m4-shift-overview"><section className="m4-panel"><div className="m4-panel-head"><h2><Clock3 size={18} className="inline" /> Ca hiện tại</h2><span className="m4-badge">Đang mở</span></div>
          <p className="m4-muted" style={{ marginBottom: 20 }}>{current.ca.ten_thu_ngan} · Bắt đầu {dateTime(current.ca.bat_dau)}</p>
          <dl className="m4-facts"><div><dt>Tiền mặt đầu ca</dt><dd>{vnd(current.ca.tien_dau_ca)}</dd></div><div><dt>Tiền mặt dự kiến</dt><dd>{vnd(current.tien_du_kien)}</dd></div><div><dt>Tổng giảm giá</dt><dd>{vnd(current.tong_giam_gia)}</dd></div><div><dt>Món hủy / hết món trong đơn đã thu</dt><dd>{current.so_mon_huy}</dd></div></dl>
          <div className={`m4-alert${current.don_cho_thanh_toan ? "" : " success"}`} style={{ marginTop: 24 }}>{current.don_cho_thanh_toan ? `Còn ${current.don_cho_thanh_toan} đơn chờ thanh toán thuộc ca. Hãy xử lý các đơn trước khi chốt ca.` : "Không còn đơn chờ thanh toán thuộc ca. Có thể kiểm đếm và chốt ca."}</div>
        </section><section className="m4-panel"><h2>Kiểm đếm cuối ca</h2>
          <label className="m4-field" style={{ marginTop: 20 }}>Tiền mặt thực tế (VND)<input type="number" min="0" max={1e12} step="1" placeholder="Nhập số tiền đã kiểm đếm" value={actual} onChange={e => setActual(e.target.value)} /></label>
          <div className="m4-panel-head"><span>Chênh lệch</span><strong>{validMoney(actual) ? vnd(Number(actual) - current.tien_du_kien) : "—"}</strong></div>
          <label className="m4-field">Ghi chú đối soát<textarea rows={2} maxLength={500} value={note} onChange={e => setNote(e.target.value)} placeholder="Giải thích chênh lệch nếu có" /></label>
          <button className="m4-btn primary full" disabled={busy || !!current.don_cho_thanh_toan || !validMoney(actual)} onClick={() => setConfirm(true)}><LockKeyhole size={16} /> Chốt ca làm việc</button>
        </section></div>
      </> : <section className="m4-panel" style={{ marginBottom: 20 }}><h2>Mở ca làm việc</h2><p className="m4-muted" style={{ margin: "8px 0 18px" }}>Bạn chưa có ca đang mở. Mỗi thu ngân chỉ mở được một ca tại một thời điểm.</p>
        <form className="m4-filter" onSubmit={e => { e.preventDefault(); void openShift(); }}><label className="m4-field">Tiền mặt đầu ca (VND)<input type="number" min="0" max={1e12} step="1" required value={opening} onChange={e => setOpening(e.target.value)} /></label><button className="m4-btn primary" disabled={busy || !validMoney(opening)}><Play size={16} />{busy ? "Đang mở ca…" : "Mở ca"}</button></form>
      </section>}
      <section className="m4-panel"><div className="m4-panel-head"><h2>Lịch sử ca của tôi</h2><span className="m4-muted">{history.length} ca</span></div>
        <div className="m4-table-wrap"><table className="m4-table"><thead><tr><th>Bắt đầu / Kết thúc</th><th>Trạng thái</th><th className="right">Hóa đơn</th><th className="right">Doanh thu</th><th className="right">Thực đếm</th><th className="right">Chênh lệch</th><th></th></tr></thead>
          <tbody>{history.map(row => <tr key={row.ca.ma_ca}><td>{dateTime(row.ca.bat_dau)}<p className="m4-muted">{row.ca.ket_thuc ? dateTime(row.ca.ket_thuc) : "Chưa kết thúc"}</p></td><td><span className={`m4-badge${row.ca.ket_thuc ? " amber" : ""}`}>{row.ca.ket_thuc ? "Đã chốt" : "Đang mở"}</span></td><td className="right">{row.so_hoa_don}</td><td className="right">{vnd(row.doanh_thu)}</td><td className="right">{row.ca.tien_thuc_te === null ? "—" : vnd(row.ca.tien_thuc_te)}</td><td className="right">{row.chenh_lech === null ? "—" : vnd(row.chenh_lech)}</td><td><button className="m4-btn" onClick={() => setDetail(row)}>Chi tiết</button></td></tr>)}</tbody>
        </table></div>{!history.length && <div className="m4-empty">Chưa có lịch sử ca làm việc.</div>}
      </section>
    </>}
    {confirm && current && <Modal title="Xác nhận chốt ca" onClose={() => { if (!busy) setConfirm(false); }}>
      <p>Tiền dự kiến: <strong>{vnd(current.tien_du_kien)}</strong></p><p>Thực đếm: <strong>{vnd(Number(actual))}</strong></p><p>Chênh lệch: <strong>{vnd(Number(actual) - current.tien_du_kien)}</strong></p>
      <p className="m4-muted" style={{ margin: "14px 0 20px" }}>Sau khi chốt, ca sẽ được lưu vào lịch sử và không nhận thêm thanh toán.</p>
      <div className="m4-actions"><button className="m4-btn primary" disabled={busy} onClick={() => void closeShift()}>{busy ? "Đang chốt ca…" : "Đồng ý chốt ca"}</button><button className="m4-btn" disabled={busy} onClick={() => setConfirm(false)}>Quay lại</button></div>
    </Modal>}
    {detail && <Modal title="Chi tiết ca làm việc" onClose={() => setDetail(null)}><p className="m4-muted" style={{ marginBottom: 20 }}>{detail.ca.ten_thu_ngan} · {dateTime(detail.ca.bat_dau)}</p>
      <dl className="m4-facts">{[["Tiền đầu ca", vnd(detail.ca.tien_dau_ca)], ["Tiền mặt", vnd(detail.tien_mat)], ["QR giả lập", vnd(detail.chuyen_khoan)], ["Giảm giá", vnd(detail.tong_giam_gia)], ["Tiền dự kiến", vnd(detail.tien_du_kien)], ["Thực đếm", detail.ca.tien_thuc_te === null ? "—" : vnd(detail.ca.tien_thuc_te)], ["Chênh lệch", detail.chenh_lech === null ? "—" : vnd(detail.chenh_lech)], ["Hóa đơn / món hủy", `${detail.so_hoa_don} / ${detail.so_mon_huy}`]].map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      <p style={{ marginTop: 20 }}>Ghi chú: {detail.ca.ghi_chu || "Không có"}</p>
    </Modal>}
  </>;
}
