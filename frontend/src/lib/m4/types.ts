export type PaymentMethod = "TIEN_MAT" | "CHUYEN_KHOAN_QR";
export type DiscountType = "SO_TIEN" | "PHAN_TRAM";
export interface OrderItem {
  ma_chi_tiet: string; ma_mon: string; ten_mon: string; so_luong: number;
  don_gia: number; thanh_tien: number; bo_phan: "QUAY_BIA" | "BEP_NONG";
  trang_thai: "CHO_CHE_BIEN" | "DANG_LAM" | "DA_RA_MON" | "DA_HUY" | "HET_MON";
}
export interface ServiceOrder {
  ma_don: string; ma_ban: string; so_ban: string; khu_vuc: string; so_khach: number;
  ma_ca: string | null; trang_thai: string; mo_luc: string; phien_ban: number;
  cac_dot: { dot: number; thoi_gian: string; items: OrderItem[] }[];
}
export interface QuoteRequest {
  loai_giam_gia: DiscountType; gia_tri_giam: number; vat_phan_tram: number;
}
export interface Quote extends QuoteRequest {
  ma_don: string; phien_ban: number; tien_mon: number; tien_giam: number;
  sau_giam_gia: number; tien_vat: number; tong_thanh_toan: number;
}
export interface PaymentRequest extends QuoteRequest {
  phuong_thuc: PaymentMethod; tien_khach_dua: number | null; da_nhan_tien_qr: boolean;
  tong_du_kien: number; phien_ban: number;
}
export interface Invoice {
  ma_hoa_don: string; so_hoa_don: string; ma_don: string; ma_ca: string; ma_nv: string;
  ten_thu_ngan: string; thoi_gian: string; phuong_thuc: PaymentMethod;
  trang_thai: string; tien_khach_dua: number | null; tien_thua: number;
  don: ServiceOrder; tam_tinh: Quote;
}
export interface ShiftSummary {
  ca: { ma_ca: string; ma_nv: string; ten_thu_ngan: string; bat_dau: string;
    ket_thuc: string | null; tien_dau_ca: number; tien_thuc_te: number | null; ghi_chu: string };
  so_hoa_don: number; doanh_thu: number; tien_mat: number; chuyen_khoan: number;
  tong_giam_gia: number; so_mon_huy: number; tien_du_kien: number;
  chenh_lech: number | null; don_cho_thanh_toan: number;
}
export interface RevenuePoint {
  nhan: string; so_hoa_don: number; truoc_giam_gia: number; sau_giam_gia: number;
  tien_vat: number; doanh_thu: number;
}
export interface ShareStat { nhan: string; gia_tri: number; ty_le: number }
export interface ProductStat { ma_mon: string; ten_mon: string; so_luong: number; doanh_thu: number }
export interface Report {
  tu_ngay: string; den_ngay: string; tong_doanh_thu: number; truoc_giam_gia: number;
  sau_giam_gia: number; tong_vat: number; so_hoa_don: number; trung_binh_hoa_don: number;
  tong_giam_gia: number; theo_thoi_gian: RevenuePoint[]; theo_ca: RevenuePoint[];
  theo_phuong_thuc: ShareStat[]; theo_nhom_mon: ShareStat[];
  top_so_luong: ProductStat[]; top_doanh_thu: ProductStat[];
}
