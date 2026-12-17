import { apiFetch } from "./apiClient";

export type OrderStatus = "DANG_MO" | "CHO_THANH_TOAN" | "DA_THANH_TOAN" | "DA_HUY";
export type KdsStatus = "CHO_CHE_BIEN" | "DANG_LAM" | "DA_RA_MON" | "DA_HUY" | "HET_MON";
export type StationType = "QUAY_BIA" | "BEP_NONG";
export type TableEventType =
  | "MO_BAN"
  | "CHUYEN_BAN"
  | "GOP_BAN"
  | "TACH_BAN"
  | "TACH_DON"
  | "YEU_CAU_THANH_TOAN"
  | "DONG_DON";

export interface MenuCatalogItem {
  ma_mon: string;
  ma_mon_code: string;
  ten_mon: string;
  ma_danh_muc: string;
  ten_danh_muc: string;
  tram_che_bien: StationType;
  don_vi_tinh: string;
  don_gia: number;
  con_mon: boolean;
  so_luong_con_lai: number | null;
  mo_ta: string | null;
}

export interface OrderTableItem {
  ma_don_ban: string;
  ma_ban: string;
  so_ban: string;
  ten_khu_vuc: string | null;
  suc_chua: number;
  trang_thai_ban: string;
  la_ban_chinh: boolean;
  dang_phuc_vu: boolean;
  thoi_gian_gan: string;
}

export interface OrderLineItem {
  ma_chi_tiet: string;
  ma_don: string;
  ma_mon: string;
  ten_mon: string;
  don_vi_tinh: string;
  tram_che_bien: StationType;
  dot_goi: number;
  so_luong: number;
  don_gia_tai_thoi_diem_goi: number;
  thanh_tien: number;
  ghi_chu: string | null;
  trang_thai: KdsStatus;
  nguoi_goi: string | null;
  nguoi_duyet_huy: string | null;
  ten_nguoi_duyet_huy: string | null;
  ly_do_huy: string | null;
  thoi_gian_goi: string;
  thoi_gian_huy: string | null;
}

export interface OrderRound {
  dot_goi: number;
  thoi_gian_goi: string;
  so_luong_mon_hop_le: number;
  tong_tien_dot: number;
  items: OrderLineItem[];
}

export interface OrderDetail {
  ma_don: string;
  ma_don_code: string;
  ma_nv: string | null;
  ten_nhan_vien: string | null;
  ma_dat_ban: string | null;
  so_khach: number;
  dot_hien_tai: number;
  trang_thai: OrderStatus;
  don_goc_id: string | null;
  don_gop_vao_id: string | null;
  ghi_chu: string | null;
  thoi_gian_mo: string;
  thoi_gian_dong: string | null;
  danh_sach_ban: OrderTableItem[];
  cac_dot_goi: OrderRound[];
  tong_so_mon_hop_le: number;
  tong_tien_tam_tinh: number;
  so_mon_quay_bia: number;
  so_mon_bep_nong: number;
  so_mon_da_huy: number;
}

export interface TableHistoryItem {
  ma_lich_su: string;
  loai_bien_dong: TableEventType;
  ma_don_nguon: string;
  ma_don_dich: string | null;
  ma_ban_nguon: string | null;
  so_ban_nguon: string | null;
  ma_ban_dich: string | null;
  so_ban_dich: string | null;
  nguoi_thuc_hien: string | null;
  ten_nguoi_thuc_hien: string | null;
  chi_tiet: string | null;
  thoi_gian: string;
}

export function fetchOrders(options?: {
  trang_thai?: OrderStatus;
  include_closed?: boolean;
}): Promise<OrderDetail[]> {
  const params = new URLSearchParams();
  if (options?.trang_thai) params.set("trang_thai", options.trang_thai);
  if (options?.include_closed) params.set("include_closed", "true");
  const qs = params.toString();
  return apiFetch<OrderDetail[]>(`/orders${qs ? `?${qs}` : ""}`);
}

export function fetchOrderDetail(donId: string): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}`);
}

export function fetchMenuCatalog(): Promise<MenuCatalogItem[]> {
  return apiFetch<MenuCatalogItem[]>("/orders/menu-catalog");
}

export function fetchOrderHistory(donId: string): Promise<TableHistoryItem[]> {
  return apiFetch<TableHistoryItem[]>(`/orders/${donId}/history`);
}

export function openOrder(payload: {
  ma_ban_ids: string[];
  so_khach: number;
  ma_dat_ban?: string;
  ghi_chu?: string;
}): Promise<OrderDetail> {
  return apiFetch<OrderDetail>("/orders/open", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function addOrderRound(
  donId: string,
  items: { ma_mon: string; so_luong: number; ghi_chu?: string }[]
): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}/rounds`, {
    method: "POST",
    body: JSON.stringify({ items }),
  });
}

export function updateOrderItem(
  donId: string,
  chiTietId: string,
  payload: { so_luong: number; ghi_chu?: string }
): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}/items/${chiTietId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function cancelOrderItem(
  donId: string,
  chiTietId: string,
  payload: {
    ly_do_huy: string;
    quan_ly_ten_dang_nhap?: string;
    quan_ly_mat_khau?: string;
  }
): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}/items/${chiTietId}/cancel`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function transferTable(
  donId: string,
  payload: { ma_ban_nguon: string; ma_ban_dich: string; ghi_chu?: string }
): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}/transfer`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function mergeTablesOrOrders(
  donId: string,
  payload: { ma_ban_them_ids?: string[]; ma_don_bi_gop?: string; ghi_chu?: string }
): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}/merge`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function splitTableOrOrder(
  donId: string,
  payload: {
    kieu_tach: "TACH_BAN" | "TACH_DON_TAI_CHO";
    ma_ban_dich?: string;
    so_khach_moi: number;
    items: { ma_chi_tiet: string; so_luong_tach: number }[];
    ghi_chu?: string;
  }
): Promise<{ don_nguon: OrderDetail; don_moi: OrderDetail }> {
  return apiFetch<{ don_nguon: OrderDetail; don_moi: OrderDetail }>(`/orders/${donId}/split`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function requestCheckout(donId: string): Promise<OrderDetail> {
  return apiFetch<OrderDetail>(`/orders/${donId}/request-checkout`, {
    method: "POST",
  });
}
