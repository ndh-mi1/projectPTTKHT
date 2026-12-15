import { useSyncExternalStore } from "react";

export type UserRole = "PHUC_VU" | "BEP_QUAY_BIA" | "THU_NGAN" | "QUAN_LY";

export interface StaffProfile {
  ma_nv: string;
  auth_user_id: string | null;
  ho_ten: string;
  ten_dang_nhap: string;
  vai_tro: UserRole;
  so_dien_thoai: string | null;
  trang_thai: boolean;
  created_at?: string | null;
}

export const ROLE_LABELS: Record<UserRole, string> = {
  PHUC_VU: "Phục vụ bàn",
  BEP_QUAY_BIA: "Bếp / Quầy bia",
  THU_NGAN: "Thu ngân",
  QUAN_LY: "Quản lý",
};

const TOKEN_KEY = "biahoi_access_token";
const USER_KEY = "biahoi_staff_profile";
const AUTH_EVENT = "biahoi-auth-change";

let cachedRawUser: string | null = null;
let cachedParsedUser: StaffProfile | null = null;

export function saveSession(token: string, user: StaffProfile): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): StaffProfile | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(USER_KEY);
  if (raw === cachedRawUser) {
    return cachedParsedUser;
  }
  cachedRawUser = raw;
  if (!raw) {
    cachedParsedUser = null;
    return null;
  }
  try {
    cachedParsedUser = JSON.parse(raw) as StaffProfile;
  } catch {
    cachedParsedUser = null;
  }
  return cachedParsedUser;
}

export function clearSession(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
  cachedRawUser = null;
  cachedParsedUser = null;
  window.dispatchEvent(new Event(AUTH_EVENT));
}

function subscribeAuth(callback: () => void): () => void {
  if (typeof window === "undefined") return () => {};
  window.addEventListener("storage", callback);
  window.addEventListener(AUTH_EVENT, callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(AUTH_EVENT, callback);
  };
}

export function useStoredUser(): StaffProfile | null {
  return useSyncExternalStore(subscribeAuth, getStoredUser, () => null);
}
