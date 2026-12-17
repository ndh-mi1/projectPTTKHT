import { apiFetch } from "./apiClient";

export type StationType = "QUAY_BIA" | "BEP_NONG";
export type KdsStatus =
  | "CHO_CHE_BIEN"
  | "DANG_LAM"
  | "DA_RA_MON"
  | "DA_HUY"
  | "HET_MON";

export interface CategoryItem {
  ma_danh_muc: string;
  ten_danh_muc: string;
  tram_che_bien: StationType;
  thu_tu: number;
  trang_thai: boolean;
  created_at: string | null;
}

export interface MenuItem {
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
  created_at: string | null;
  updated_at: string | null;
}

export interface KdsTicket {
  ma_phieu: string;
  ma_don: string;
  ma_chi_tiet: string;
  ma_mon: string;
  ten_mon: string;
  don_vi_tinh: string;
  so_ban: string;
  dot_goi: number;
  so_luong: number;
  ghi_chu: string | null;
  tram_che_bien: StationType;
  trang_thai: KdsStatus;
  mon_da_het: boolean;
  nguoi_xu_ly: string | null;
  ten_nguoi_xu_ly: string | null;
  thoi_gian_tao: string | null;
  thoi_gian_cap_nhat: string | null;
}

export function fetchCategories(activeOnly = false): Promise<CategoryItem[]> {
  const qs = activeOnly ? "?active_only=true" : "";
  return apiFetch<CategoryItem[]>(`/menu/categories${qs}`);
}

export function createCategory(payload: {
  ten_danh_muc: string;
  tram_che_bien: StationType;
  thu_tu: number;
}): Promise<CategoryItem> {
  return apiFetch<CategoryItem>("/menu/categories", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteCategory(maDanhMuc: string): Promise<void> {
  return apiFetch<void>(`/menu/categories/${maDanhMuc}`, {
    method: "DELETE",
  });
}

export function fetchMenuItems(filters?: {
  ma_danh_muc?: string;
  tram_che_bien?: StationType;
  con_mon?: boolean;
  q?: string;
}): Promise<MenuItem[]> {
  const params = new URLSearchParams();
  if (filters?.ma_danh_muc) params.set("ma_danh_muc", filters.ma_danh_muc);
  if (filters?.tram_che_bien) params.set("tram_che_bien", filters.tram_che_bien);
  if (filters?.con_mon !== undefined) params.set("con_mon", String(filters.con_mon));
  if (filters?.q?.trim()) params.set("q", filters.q.trim());
  const qs = params.toString();
  return apiFetch<MenuItem[]>(`/menu/items${qs ? `?${qs}` : ""}`);
}

export function createMenuItem(payload: {
  ma_mon_code: string;
  ten_mon: string;
  ma_danh_muc: string;
  don_vi_tinh: string;
  don_gia: number;
  con_mon?: boolean;
  so_luong_con_lai?: number | null;
  mo_ta?: string | null;
}): Promise<MenuItem> {
  return apiFetch<MenuItem>("/menu/items", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateMenuItem(
  maMon: string,
  payload: {
    ten_mon?: string;
    ma_danh_muc?: string;
    don_vi_tinh?: string;
    don_gia?: number;
    con_mon?: boolean;
    so_luong_con_lai?: number | null;
    mo_ta?: string | null;
  }
): Promise<MenuItem> {
  return apiFetch<MenuItem>(`/menu/items/${maMon}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function patchMenuAvailability(
  maMon: string,
  payload: {
    con_mon?: boolean;
    so_luong_con_lai?: number | null;
    clear_stock_limit?: boolean;
  }
): Promise<MenuItem> {
  return apiFetch<MenuItem>(`/menu/items/${maMon}/availability`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteMenuItem(maMon: string): Promise<void> {
  return apiFetch<void>(`/menu/items/${maMon}`, {
    method: "DELETE",
  });
}

export function fetchKdsTickets(filters?: {
  station?: StationType;
  trang_thai?: KdsStatus;
  include_completed?: boolean;
}): Promise<KdsTicket[]> {
  const params = new URLSearchParams();
  if (filters?.station) params.set("station", filters.station);
  if (filters?.trang_thai) params.set("trang_thai", filters.trang_thai);
  if (filters?.include_completed) params.set("include_completed", "true");
  const qs = params.toString();
  return apiFetch<KdsTicket[]>(`/kds/tickets${qs ? `?${qs}` : ""}`);
}

export function updateKdsTicketStatus(
  maPhieu: string,
  trangThai: KdsStatus
): Promise<KdsTicket> {
  return apiFetch<KdsTicket>(`/kds/tickets/${maPhieu}/status`, {
    method: "PATCH",
    body: JSON.stringify({ trang_thai: trangThai }),
  });
}
