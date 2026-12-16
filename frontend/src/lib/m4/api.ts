import { ApiError } from "@/lib/apiClient";
import { getAccessToken } from "@/lib/auth";
import { getSupabaseClient } from "@/lib/supabase";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export async function m4Api<T>(path: string, options: RequestInit = {}): Promise<T> {
  let token = getAccessToken();
  if (!token) {
    const supabase = getSupabaseClient();
    if (supabase) token = (await supabase.auth.getSession()).data.session?.access_token ?? null;
  }
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body) headers.set("Content-Type", "application/json");
  try {
    const response = await fetch(`${BASE}${path}`, {
      ...options, headers, cache: "no-store", signal: options.signal ? AbortSignal.any([options.signal, AbortSignal.timeout(15000)]) : AbortSignal.timeout(15000),
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new ApiError(response.status, typeof body?.detail === "string" ? body.detail : "Yêu cầu không thành công. Vui lòng thử lại.");
    }
    return await response.json() as T;
  } catch (error) {
    if (error instanceof ApiError || (error instanceof DOMException && error.name === "AbortError")) throw error;
    throw new Error("Không kết nối được Backend. Kiểm tra máy chủ API và cấu hình địa chỉ kết nối.");
  }
}

export function post(body: unknown): RequestInit {
  return { method: "POST", body: JSON.stringify(body) };
}

export function query(values: Record<string, string>) {
  return new URLSearchParams(Object.entries(values).filter(([, v]) => v !== "")).toString();
}

export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : "Có lỗi xảy ra. Vui lòng thử lại.";
}
