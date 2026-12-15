import { apiFetch } from "./apiClient";
import type { StaffProfile, UserRole } from "./auth";

export type TableStatus = "TRONG" | "DANG_PHUC_VU" | "DA_DAT" | "CHO_THANH_TOAN";
export type ReservationStatus = "CHO_DEN" | "DA_NHAN_BAN" | "DA_HUY" | "QUA_GIO";

export interface LoginResponse {
  access_token: string;
  token_type: string;
  redirect_to: string;
  nhan_vien: StaffProfile;
}

export interface AreaItem {
  ma_khu_vuc: string;
  ten_khu_vuc: string;
  mo_ta: string | null;
  thu_tu: number;
  tong_ban: number;
  ban_trong: number;
}

export interface TableItem {
  ma_ban: string;
  so_ban: string;
  suc_chua: number;
  trang_thai: TableStatus;
  ma_khu_vuc: string;
  ten_khu_vuc: string | null;
  ghi_chu: string | null;
  updated_at: string | null;
}

export interface ReservationItem {
  ma_dat_ban: string;
  ma_ban: string;
  so_ban: string;
  ten_khu_vuc: string | null;
  ma_kh: string;
  ten_kh: string;
  so_dien_thoai: string;
  ma_nv: string | null;
  thoi_gian_den: string;
  so_khach: number;
  trang_thai: ReservationStatus;
  ghi_chu: string | null;
  qua_gio_15p: boolean;
  created_at: string | null;
}

// --- Auth ---
export function loginStaff(ten_dang_nhap: string, mat_khau: string): Promise<LoginResponse> {
  return apiFetch<LoginResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ ten_dang_nhap, mat_khau }),
  });
}

// --- Areas ---
export function fetchAreas(): Promise<AreaItem[]> {
  return apiFetch<AreaItem[]>("/areas");
}

export function createArea(payload: {
  ten_khu_vuc: string;
  mo_ta?: string;
  thu_tu: number;
}): Promise<AreaItem> {
  return apiFetch<AreaItem>("/areas", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// --- Tables ---
export function fetchTables(areaId?: string, status?: TableStatus): Promise<TableItem[]> {
  const params = new URLSearchParams();
  if (areaId) params.set("area_id", areaId);
  if (status) params.set("trang_thai", status);
  const qs = params.toString();
  return apiFetch<TableItem[]>(`/tables${qs ? `?${qs}` : ""}`);
}

export function createTable(payload: {
  so_ban: string;
  suc_chua: number;
  ma_khu_vuc: string;
  ghi_chu?: string;
}): Promise<TableItem> {
  return apiFetch<TableItem>("/tables", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function patchTableStatus(tableId: string, trang_thai: TableStatus): Promise<TableItem> {
  return apiFetch<TableItem>(`/tables/${tableId}/status`, {
    method: "PATCH",
    body: JSON.stringify({ trang_thai }),
  });
}

export function deleteTable(tableId: string): Promise<void> {
  return apiFetch<void>(`/tables/${tableId}`, { method: "DELETE" });
}

// --- Reservations ---
export function fetchReservations(trang_thai?: ReservationStatus): Promise<ReservationItem[]> {
  const qs = trang_thai ? `?trang_thai=${trang_thai}` : "";
  return apiFetch<ReservationItem[]>(`/reservations${qs}`);
}

export function createReservation(payload: {
  ma_ban: string;
  ten_kh: string;
  so_dien_thoai: string;
  thoi_gian_den: string;
  so_khach: number;
  ghi_chu?: string;
}): Promise<ReservationItem> {
  return apiFetch<ReservationItem>("/reservations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function checkInReservation(id: string): Promise<ReservationItem> {
  return apiFetch<ReservationItem>(`/reservations/${id}/check-in`, { method: "PATCH" });
}

export function cancelReservation(id: string): Promise<ReservationItem> {
  return apiFetch<ReservationItem>(`/reservations/${id}/cancel`, { method: "PATCH" });
}

export function expireOverdueReservations(): Promise<{ so_don_qua_gio: number; message: string }> {
  return apiFetch<{ so_don_qua_gio: number; message: string }>("/reservations/expire-overdue", {
    method: "POST",
  });
}

// --- Staff (QUAN_LY) ---
export function fetchStaffList(): Promise<StaffProfile[]> {
  return apiFetch<StaffProfile[]>("/staff");
}

export function createStaff(payload: {
  ho_ten: string;
  ten_dang_nhap: string;
  mat_khau: string;
  vai_tro: UserRole;
  so_dien_thoai?: string;
}): Promise<StaffProfile> {
  return apiFetch<StaffProfile>("/staff", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateStaff(
  staffId: string,
  payload: { vai_tro?: UserRole; trang_thai?: boolean; ho_ten?: string; so_dien_thoai?: string }
): Promise<StaffProfile> {
  return apiFetch<StaffProfile>(`/staff/${staffId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
