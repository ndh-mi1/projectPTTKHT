"use client";

import Link from "next/link";
import { useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { ArrowUpRight, Printer, RefreshCw, X } from "lucide-react";
import type { Invoice, Quote, ServiceOrder } from "@/lib/m4/types";
import "./m4.css";

export const vnd = (value: number) => new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND", maximumFractionDigits: 0 }).format(value);
export const dateTime = (value: string) => new Intl.DateTimeFormat("vi-VN", { dateStyle: "short", timeStyle: "short", timeZone: "Asia/Ho_Chi_Minh" }).format(new Date(value));
export const methodLabel = (value: string) => value === "TIEN_MAT" ? "Tiền mặt" : "QR giả lập";

export function Header({ report = false }: { report?: boolean }) {
  return <header className="m4-header">
      <div><p className="m4-eyebrow">Vận hành nhà hàng · Gói D</p>
        <h1>{report ? "Tổng quan doanh thu" : "Không gian thu ngân"}</h1>
        <p className="m4-muted">{report ? "Theo dõi hiệu quả kinh doanh từ hóa đơn đã thanh toán." : "Kiểm tra đơn, thanh toán và đối soát ca làm việc."}</p>
      </div>
      <div className="m4-actions"><span className="m4-badge amber">● Dữ liệu mô phỏng</span>
        <Link className="m4-btn" href={report ? "/cashier" : "/reports"}>{report ? "Đến thu ngân" : "Xem báo cáo"}<ArrowUpRight size={15} /></Link>
      </div>
    </header>;
}

export function Alert({ children, success = false }: { children: ReactNode; success?: boolean }) {
  return <div role={success ? "status" : "alert"} className={`m4-alert${success ? " success" : ""}`}>{children}</div>;
}

export function Loading() {
  return <div className="m4-empty" role="status"><RefreshCw size={18} className="inline animate-spin" /> Đang tải dữ liệu…</div>;
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return createPortal(<dialog ref={ref} className="m4 m4-dialog" aria-label={title} onCancel={e => { e.preventDefault(); onClose(); }}>
    <div className="m4-dialog-content"><div className="m4-panel-head m4-no-print"><h2>{title}</h2><button type="button" aria-label="Đóng hộp thoại" className="m4-btn" onClick={onClose}><X size={16} /></button></div>{children}</div>
  </dialog>, document.body);
}

export function OrderLines({ order }: { order: ServiceOrder }) {
  return <>{order.cac_dot.map(batch => <div key={batch.dot}>
    <div className="m4-round"><strong>Đợt gọi {batch.dot}</strong><span>{dateTime(batch.thoi_gian)}</span></div>
    <div className="m4-table-wrap"><table className="m4-table"><thead><tr><th>Món</th><th className="right">SL</th><th className="right">Đơn giá</th><th className="right">Thành tiền</th></tr></thead>
      <tbody>{batch.items.map(item => {
        const excluded = item.trang_thai === "DA_HUY" || item.trang_thai === "HET_MON";
        return <tr key={item.ma_chi_tiet} className={excluded ? "m4-cancelled" : ""}>
          <td><span className="item-name">{item.ten_mon}</span>{excluded && <p className="m4-muted">{item.trang_thai === "DA_HUY" ? "Đã hủy" : "Hết món"} · Không tính tiền</p>}</td>
          <td className="right">{item.so_luong}</td><td className="right">{vnd(item.don_gia)}</td><td className="right">{vnd(item.thanh_tien)}</td>
        </tr>;
      })}</tbody>
    </table></div>
  </div>)}</>;
}

export function Totals({ quote }: { quote: Quote }) {
  return <div className="m4-totals">
    <div><span>Tiền món</span><strong>{vnd(quote.tien_mon)}</strong></div>
    <div><span>Giảm giá {quote.loai_giam_gia === "PHAN_TRAM" ? `(${quote.gia_tri_giam}%)` : ""}</span><span>−{vnd(quote.tien_giam)}</span></div>
    <div><span>Sau giảm giá</span><span>{vnd(quote.sau_giam_gia)}</span></div>
    <div><span>VAT ({quote.vat_phan_tram}%)</span><span>{vnd(quote.tien_vat)}</span></div>
    <div className="m4-grand"><span>Tổng cộng</span><span>{vnd(quote.tong_thanh_toan)}</span></div>
  </div>;
}

export interface ReceiptData { order: ServiceOrder; quote: Quote; invoice?: Invoice }

export function Receipt({ data, onClose }: { data: ReceiptData; onClose: () => void }) {
  return <Modal title={data.invoice ? "Chi tiết hóa đơn" : "Phiếu tạm tính"} onClose={onClose}>
    <PrintableReceipt data={data} />
    <div className="m4-actions m4-no-print" style={{ marginTop: 20 }}><button className="m4-btn primary" onClick={() => window.print()}><Printer size={16} /> In {data.invoice ? "hóa đơn" : "tạm tính"}</button><button className="m4-btn" onClick={onClose}>Đóng</button></div>
  </Modal>;
}

export function PrintableReceipt({ data }: { data: ReceiptData }) {
  const { order, quote, invoice } = data;
  return <article className="m4-print m4-receipt">
      <div className="m4-receipt-head"><p className="m4-eyebrow">Bia Hơi POS · Nhóm 11</p><h2>{invoice ? "HÓA ĐƠN THANH TOÁN" : "PHIẾU TẠM TÍNH"}</h2><p className="m4-muted">BẢN MÔ PHỎNG · KHÔNG PHẢI HÓA ĐƠN THUẾ</p></div>
      {invoice && <p style={{ overflowWrap: "anywhere" }}><strong>{invoice.so_hoa_don}</strong></p>}
      <div className="m4-receipt-meta"><span>Bàn: <strong>{order.so_ban}</strong> · {order.khu_vuc}</span><span>Số khách: {order.so_khach}</span>
        <span>{dateTime(invoice?.thoi_gian ?? order.mo_luc)}</span><span>{invoice ? `Thu ngân: ${invoice.ten_thu_ngan}` : "Chưa xác nhận thanh toán"}</span>
        {invoice && <><span>Ca: {invoice.ma_ca}</span><span>Phương thức: {methodLabel(invoice.phuong_thuc)}</span></>}
      </div>
      <OrderLines order={order} /><Totals quote={quote} />
      {invoice?.phuong_thuc === "TIEN_MAT" && <div className="m4-totals"><div><span>Tiền khách đưa</span><span>{vnd(invoice.tien_khach_dua ?? 0)}</span></div><div><span>Tiền thừa trả khách</span><strong>{vnd(invoice.tien_thua)}</strong></div></div>}
      <p className="m4-receipt-note">{invoice ? "Cảm ơn quý khách. Hẹn gặp lại!" : "Vui lòng kiểm tra món trước khi thanh toán."}</p>
    </article>;
}

export function Kpis({ values }: { values: { label: string; value: string }[] }) {
  return <div className="m4-kpis">{values.map(v => <div className="m4-kpi" key={v.label}><span>{v.label}</span><strong>{v.value}</strong></div>)}</div>;
}
