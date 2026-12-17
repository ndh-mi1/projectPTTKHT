"use client";

import { useCallback, useEffect, useState } from "react";
import { Banknote, CreditCard, Printer, QrCode, RefreshCw, Users } from "lucide-react";
import { errorMessage, m4Api, post } from "@/lib/m4/api";
import type { Invoice, PaymentMethod, Quote, QuoteRequest, ServiceOrder, ShiftSummary } from "@/lib/m4/types";
import { Alert, Header, Loading, Modal, OrderLines, Receipt, Totals, dateTime, vnd, type ReceiptData } from "./shared";
import { InvoiceList } from "./InvoiceList";
import { ShiftManager } from "./ShiftManager";
import { useM4Resource } from "./useM4Resource";

export default function CashierWorkspace() {
  const [tab, setTab] = useState<"cashier" | "invoices" | "shifts">("cashier");
  const [receipt, setReceipt] = useState<ReceiptData | null>(null);
  return <div className="m4" lang="vi"><Header />
    <div className="m4-tabs" role="tablist" aria-label="Chức năng thu ngân">
      {([["cashier", "Thanh toán"], ["invoices", "Hóa đơn"], ["shifts", "Ca làm việc"]] as const).map(([id, title]) => <button key={id} role="tab" aria-selected={tab === id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}>{title}</button>)}
    </div>
    <div role="tabpanel" key={tab}>
      {tab === "cashier" && <PaymentDesk onReceipt={setReceipt} />}
      {tab === "invoices" && <InvoiceList onReceipt={setReceipt} />}
      {tab === "shifts" && <ShiftManager />}
    </div>
    {receipt && <Receipt data={receipt} onClose={() => setReceipt(null)} />}
  </div>;
}

function PaymentDesk({ onReceipt }: { onReceipt: (data: ReceiptData) => void }) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [quote, setQuote] = useState<Quote | null>(null);
  const [discount, setDiscount] = useState("0");
  const [discountType, setDiscountType] = useState<QuoteRequest["loai_giam_gia"]>("SO_TIEN");
  const [vatInput, setVat] = useState<string | null>(null);
  const [method, setMethod] = useState<PaymentMethod>("TIEN_MAT");
  const [cash, setCash] = useState("");
  const [qrConfirmed, setQrConfirmed] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [paying, setPaying] = useState(false);
  const [quoteError, setQuoteError] = useState("");

  const loader = useCallback((signal: AbortSignal) => Promise.all([
    m4Api<ServiceOrder[]>("/billing/orders", { signal }),
    m4Api<ShiftSummary | null>("/billing/shifts/current", { signal }),
    m4Api<QuoteRequest>("/billing/settings", { signal }),
  ]), []);
  const { data, loading, error: loadError, refresh } = useM4Resource(loader);
  const orders = data?.[0] ?? [];
  const order = orders.find(row => row.ma_don === selectedId) ?? orders[0] ?? null;
  const shift = data?.[1] ?? null;
  const handover = order?.ma_ca && shift && order.ma_ca !== shift.ca.ma_ca ? order.ma_ca : null;
  const vat = vatInput ?? (data ? String(data[2].vat_phan_tram) : "");

  useEffect(() => {
    if (!order) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        if (discount === "" || vat === "" || !Number.isFinite(Number(discount)) || !Number.isFinite(Number(vat))) throw new Error("Vui lòng nhập giảm giá và VAT hợp lệ.");
        const result = await m4Api<Quote>(`/billing/orders/${order.ma_don}/quote`, {
          ...post({ loai_giam_gia: discountType, gia_tri_giam: Number(discount), vat_phan_tram: Number(vat) }), signal: controller.signal,
        });
        if (!controller.signal.aborted) { setQuote(result); setQuoteError(""); }
      } catch (e) { if (!controller.signal.aborted) { setQuote(null); setQuoteError(errorMessage(e)); } }
    }, 250);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [order, discount, discountType, vat]);

  const validCash = cash !== "" && Number.isSafeInteger(Number(cash)) && Number(cash) >= (quote?.tong_thanh_toan ?? Infinity) && Number(cash) <= 1e12;
  const canPay = !!order && !!quote && !!shift && !loading && !paying && (method === "TIEN_MAT" ? validCash : qrConfirmed);

  async function pay() {
    if (!order || !quote || !canPay) return;
    setPaying(true); setError("");
    try {
      const invoice = await m4Api<Invoice>(`/billing/orders/${order.ma_don}/pay`, post({
        loai_giam_gia: quote.loai_giam_gia, gia_tri_giam: quote.gia_tri_giam, vat_phan_tram: quote.vat_phan_tram,
        phuong_thuc: method, tien_khach_dua: method === "TIEN_MAT" ? Number(cash) : null,
        da_nhan_tien_qr: method === "CHUYEN_KHOAN_QR" && qrConfirmed,
        ma_ca_ban_giao: handover, ma_ca_nhan: shift?.ca.ma_ca,
        tong_du_kien: quote.tong_thanh_toan, phien_ban: quote.phien_ban,
      }));
      setConfirm(false); setCash(""); setQrConfirmed(false); setDiscount("0");
      setNotice(`Thanh toán thành công bàn ${invoice.don.so_ban}. Tiền thừa: ${vnd(invoice.tien_thua)}.`);
      onReceipt({ order: invoice.don, quote: invoice.tam_tinh, invoice });
      setQuote(null); refresh();
    } catch (e) { setConfirm(false); setError(`${errorMessage(e)} Nếu kết nối bị ngắt, kiểm tra danh sách hóa đơn trước khi thử lại.`); }
    finally { setPaying(false); }
  }

  function selectOrder(selected: ServiceOrder) {
    setSelectedId(selected.ma_don); setQuote(null); setQuoteError(""); setCash(""); setQrConfirmed(false); setDiscount("0"); setNotice(""); setError("");
  }

  return <>
    {(error || loadError) && <Alert>{error || loadError}</Alert>}{notice && <Alert success>{notice}</Alert>}
    <div className="m4-panel-head"><p className="m4-muted">{shift ? `Ca đang mở từ ${dateTime(shift.ca.bat_dau)} · ${shift.ca.ten_thu_ngan}` : "Chưa có ca làm việc. Mở ca tại tab Ca làm việc để thanh toán."}</p>
      <button className="m4-btn" onClick={() => { setError(""); setQuote(null); refresh(); }} disabled={loading || paying}><RefreshCw size={14} /> Làm mới</button></div>
    {loading ? <Loading /> : <div className="m4-grid">
      <section className="m4-panel"><div className="m4-panel-head"><h2>Chờ thanh toán</h2><span className="m4-badge amber">{orders.length} bàn</span></div>
        <div className="m4-stack">{orders.map(row => <button className={`m4-table-choice${order?.ma_don === row.ma_don ? " selected" : ""}`} key={row.ma_don} onClick={() => selectOrder(row)}>
          <div className="m4-panel-head" style={{ marginBottom: 6 }}><strong>{row.so_ban}</strong><Users size={16} /></div>
          <p>{row.khu_vuc} · {row.so_khach} khách</p><p>{row.cac_dot.length} đợt gọi · Mở {dateTime(row.mo_luc)}</p>
        </button>)}</div>
        {!orders.length && <div className="m4-empty">Đã xử lý hết đơn chờ thanh toán.</div>}
      </section>
      <section className="m4-panel">{order ? <>
        <div className="m4-panel-head"><div><h2>Chi tiết bàn {order.so_ban}</h2><p className="m4-muted">{order.khu_vuc} · {order.so_khach} khách</p></div><span className="m4-badge">Chờ thanh toán</span></div>
        <OrderLines order={order} />
        <p className="m4-muted" style={{ marginTop: 18 }}>Giá được lưu tại thời điểm gọi món. Món đã hủy hoặc hết món được loại khỏi tạm tính.</p>
      </> : <div className="m4-empty">Chọn bàn để xem chi tiết đơn.</div>}</section>
      <section className="m4-panel m4-checkout"><h2>Thông tin thanh toán</h2>
        <p className="m4-muted" style={{ margin: "6px 0 20px" }}>Tổng tiền được tính và kiểm tra tại Backend.</p>
        <div className="m4-input-row"><label className="m4-field">Loại giảm giá<select value={discountType} onChange={e => { setDiscountType(e.target.value as QuoteRequest["loai_giam_gia"]); setDiscount("0"); setQuote(null); }}><option value="SO_TIEN">Số tiền (VND)</option><option value="PHAN_TRAM">Phần trăm (%)</option></select></label>
          <label className="m4-field">Giảm giá<input type="number" min="0" max={discountType === "PHAN_TRAM" ? 100 : 1e12} step={discountType === "PHAN_TRAM" ? "0.01" : "1"} value={discount} onChange={e => { setDiscount(e.target.value); setQuote(null); }} /></label></div>
        <label className="m4-field">VAT (%)<input type="number" min="0" max="100" step="0.01" value={vat} onChange={e => { setVat(e.target.value); setQuote(null); }} /></label>
        {quoteError && <Alert>{quoteError}</Alert>}
        {order && !quote && !quoteError && <p className="m4-muted" role="status">Đang cập nhật tạm tính…</p>}
        {quote && <Totals quote={quote} />}
        <p className="m4-field">Phương thức thanh toán</p>
        <div className="m4-payment"><button className={`m4-btn${method === "TIEN_MAT" ? " selected" : ""}`} onClick={() => { setMethod("TIEN_MAT"); setQrConfirmed(false); }}><Banknote size={17} /> Tiền mặt</button>
          <button className={`m4-btn${method === "CHUYEN_KHOAN_QR" ? " selected" : ""}`} onClick={() => { setMethod("CHUYEN_KHOAN_QR"); setQrConfirmed(false); }}><QrCode size={17} /> QR giả lập</button></div>
        {method === "TIEN_MAT" ? <><label className="m4-field">Tiền khách đưa (VND)<input type="number" min="0" max={1e12} step="1" value={cash} onChange={e => setCash(e.target.value)} placeholder="Nhập số tiền nhận" /></label>
          <div className="m4-panel-head"><span className="m4-muted">Tiền thừa</span><strong>{quote && validCash ? vnd(Number(cash) - quote.tong_thanh_toan) : "—"}</strong></div></>
          : <div className="m4-connection"><p><QrCode size={26} /> Mô phỏng chuyển khoản cho bàn {order?.so_ban ?? "—"}. Không có tài khoản ngân hàng hay giao dịch thực.</p>
            <label className="m4-check"><input type="checkbox" checked={qrConfirmed} onChange={e => setQrConfirmed(e.target.checked)} />Xác nhận đã nhận đủ tiền QR giả lập</label></div>}
        <button className="m4-btn primary full" disabled={!canPay} onClick={() => setConfirm(true)}><CreditCard size={16} />{paying ? "Đang xử lý…" : "Xác nhận thanh toán"}</button>
        <button className="m4-btn full" style={{ marginTop: 9 }} disabled={!order || !quote || paying} onClick={() => { if (order && quote) onReceipt({ order, quote }); }}><Printer size={15} /> In phiếu tạm tính</button>
      </section>
    </div>}
    {confirm && quote && order && <Modal title="Xác nhận thanh toán" onClose={() => { if (!paying) setConfirm(false); }}>
      {handover && <p><strong>Nhận bàn giao từ ca {handover.slice(0, 8)}</strong>. Doanh thu đơn này sẽ được tính vào ca hiện tại của bạn.</p>}
      <p>Thanh toán bàn <strong>{order.so_ban}</strong> với số tiền <strong>{vnd(quote.tong_thanh_toan)}</strong> bằng {method === "TIEN_MAT" ? "tiền mặt" : "QR giả lập"}?</p>
      <p className="m4-muted" style={{ margin: "12px 0 20px" }}>Hóa đơn sẽ được lưu, đơn phục vụ đóng và bàn được giải phóng trong dữ liệu mô phỏng.</p>
      <div className="m4-actions"><button className="m4-btn primary" disabled={!canPay} onClick={() => void pay()}>{paying ? "Đang thanh toán…" : handover ? "Nhận bàn giao và thanh toán" : "Đồng ý thanh toán"}</button><button className="m4-btn" disabled={paying} onClick={() => setConfirm(false)}>Quay lại</button></div>
    </Modal>}
  </>;
}
