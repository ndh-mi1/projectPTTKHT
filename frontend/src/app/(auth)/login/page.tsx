"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError } from "@/lib/apiClient";
import { saveSession } from "@/lib/auth";
import { loginStaff } from "@/lib/m1Api";

const DEMO_ACCOUNTS = [
  { username: "quanly01", name: "Nguyễn Đình Huy · Quản lý", target: "/tables + /staff", locked: false },
  { username: "phucvu01", name: "Nguyễn Công Huy · Phục vụ", target: "/tables", locked: false },
  { username: "bep01", name: "Nguyễn Hoàng Long · Bếp & Quầy bia", target: "/kds", locked: false },
  { username: "thungan01", name: "Hoàng Quốc Việt · Thu ngân", target: "/tables", locked: false },
  { username: "nghiviec01", name: "Trần Văn Khóa · Đã vô hiệu hóa", target: "403 · Tài khoản khóa", locked: true },
];

const ROLE_ROUTES = [
  { role: "PHUC_VU", scope: "Sơ đồ bàn, đặt bàn, mở bàn và gọi món theo đợt", path: "/tables" },
  { role: "BEP_QUAY_BIA", scope: "Nhận phiếu quầy rót bia & bếp nóng, báo hết món", path: "/kds" },
  { role: "THU_NGAN", scope: "Kiểm tra tạm tính, thu tiền mặt/QR và chốt ca", path: "/tables" },
  { role: "QUAN_LY", scope: "Quản trị nhân sự, khu vực/bàn, duyệt hủy món & báo cáo", path: "/tables" },
];

export default function LoginPage() {
  const router = useRouter();
  const [tenDangNhap, setTenDangNhap] = useState("");
  const [matKhau, setMatKhau] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<{ username?: string; password?: string }>({});
  const [statusMsg, setStatusMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setStatusMsg(null);
    const errs: { username?: string; password?: string } = {};
    if (!tenDangNhap.trim()) errs.username = "Nhập tên đăng nhập được cấp (ví dụ: phucvu01).";
    if (!matKhau) errs.password = "Nhập mật khẩu ca làm việc.";
    setFieldErrors(errs);
    if (Object.keys(errs).length > 0) {
      setStatusMsg({
        type: "err",
        text: `Có ${Object.keys(errs).length} trường cần kiểm tra trước khi đăng nhập.`,
      });
      return;
    }

    setLoading(true);
    try {
      const res = await loginStaff(tenDangNhap.trim(), matKhau);
      saveSession(res.access_token, res.nhan_vien);
      setStatusMsg({
        type: "ok",
        text: `Đăng nhập thành công (${res.nhan_vien.ho_ten}). Đang chuyển sang ${res.redirect_to}...`,
      });
      router.push(res.redirect_to);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? `HTTP ${err.status}: ${err.message}`
          : err instanceof Error
            ? err.message
            : "Không kết nối được tới máy chủ API.";
      setStatusMsg({ type: "err", text: msg });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-white text-[#0a0a0a]">
      <a
        href="#main-login"
        className="fixed left-4 top-2 z-50 -translate-y-24 rounded-lg bg-[#0a0a0a] px-4 py-2 text-sm font-medium text-white focus:translate-y-0"
      >
        Bỏ qua tới biểu mẫu đăng nhập
      </a>

      <header className="h-16 border-b border-black/12 bg-white">
        <div className="mx-auto flex h-full max-w-[1280px] items-center justify-between px-6 lg:px-10">
          <div className="flex items-center gap-2.5 text-lg font-semibold tracking-tight">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <rect x="2" y="3" width="20" height="4.5" rx="1.5" fill="#0a0a0a" />
              <rect x="2" y="10" width="13" height="4.5" rx="1.5" fill="#0a0a0a" />
              <rect x="17" y="10" width="5" height="11" rx="1.5" fill="#d92b21" />
              <rect x="2" y="17" width="13" height="4" rx="1.5" fill="#0a0a0a" />
            </svg>
            <span>Bia Hơi POS</span>
          </div>
          <span className="font-mono text-[13px] text-[#595959]">Nhóm 11 · MI3120 · Module 1</span>
        </div>
      </header>

      <main
        id="main-login"
        className="mx-auto grid max-w-[1280px] grid-cols-1 gap-10 px-6 py-10 lg:grid-cols-12 lg:gap-12 lg:px-10"
      >
        {/* Cột trái: Form đăng nhập */}
        <section className="enter-once space-y-6 lg:col-span-5" aria-labelledby="login-heading">
          <div>
            <p className="font-mono text-[13px] text-[#595959]">Phân hệ 1 · UC01 · Xác thực &amp; RBAC</p>
            <h1 id="login-heading" className="mt-2 text-4xl font-medium leading-[1.08] tracking-[-0.038em]">
              Đăng nhập ca làm việc
            </h1>
            <p className="mt-3 text-base text-[#595959]">
              Nhập tên đăng nhập và mật khẩu để truy cập đúng màn hình Sơ đồ bàn, Quầy bia, Thu ngân hoặc Quản lý.
            </p>
          </div>

          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <div>
              <label htmlFor="username" className="mb-1.5 block text-sm font-medium">
                Tên đăng nhập
              </label>
              <input
                id="username"
                name="ten_dang_nhap"
                autoComplete="username"
                value={tenDangNhap}
                onChange={(e) => setTenDangNhap(e.target.value)}
                aria-invalid={Boolean(fieldErrors.username)}
                aria-describedby="username-error"
                placeholder="Ví dụ: phucvu01"
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3.5 text-base"
              />
              {fieldErrors.username && (
                <p id="username-error" role="alert" className="mt-1 text-[13px] text-[#b42318]">
                  {fieldErrors.username}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-sm font-medium">
                Mật khẩu
              </label>
              <div className="relative flex items-center">
                <input
                  id="password"
                  name="mat_khau"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={matKhau}
                  onChange={(e) => setMatKhau(e.target.value)}
                  aria-invalid={Boolean(fieldErrors.password)}
                  aria-describedby="password-error"
                  placeholder="Nhập mật khẩu ca làm việc"
                  className="h-12 w-full rounded-lg border border-black/24 bg-white pl-3.5 pr-14 text-base"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
                  aria-pressed={showPassword}
                  className="absolute right-1 h-11 w-11 rounded-md text-[13px] font-medium text-[#595959] hover:bg-[#f2f2f2] hover:text-[#0a0a0a]"
                >
                  {showPassword ? "Ẩn" : "Hiện"}
                </button>
              </div>
              {fieldErrors.password && (
                <p id="password-error" role="alert" className="mt-1 text-[13px] text-[#b42318]">
                  {fieldErrors.password}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="flex h-12 w-full items-center justify-center gap-2 rounded-lg bg-[#d92b21] px-6 text-base font-medium text-white transition hover:bg-[#b82219] disabled:opacity-60"
            >
              <span>{loading ? "Đang xác thực..." : "Đăng nhập vào ca"}</span>
              <span aria-hidden="true">→</span>
            </button>

            {statusMsg && (
              <p
                role="status"
                aria-live="polite"
                className={`rounded-lg border px-3.5 py-3 text-sm ${
                  statusMsg.type === "ok"
                    ? "border-[#136f3a]/25 bg-[#eef8f2] text-[#136f3a]"
                    : "border-[#b42318]/25 bg-[#fef3f2] text-[#b42318]"
                }`}
              >
                {statusMsg.text}
              </p>
            )}
          </form>

          <div className="border-t border-black/12 pt-5">
            <div className="mb-2 flex items-baseline justify-between">
              <h2 className="text-[15px] font-semibold">Tài khoản mẫu trong hệ thống</h2>
              <span className="font-mono text-[13px] text-[#595959]">Mật khẩu: 123456</span>
            </div>
            <ul className="divide-y divide-black/12 border-y border-black/12">
              {DEMO_ACCOUNTS.map((acc) => (
                <li key={acc.username}>
                  <button
                    type="button"
                    onClick={() => {
                      setTenDangNhap(acc.username);
                      setMatKhau("123456");
                      setFieldErrors({});
                      setStatusMsg(null);
                    }}
                    className="grid min-h-[46px] w-full grid-cols-[104px_1fr_auto] items-center gap-3 px-1 py-2 text-left text-sm transition hover:bg-[#f2f2f2] hover:pl-2.5"
                  >
                    <span className="font-mono text-[13px] font-medium">{acc.username}</span>
                    <span className="text-[#595959]">{acc.name}</span>
                    <span className={`font-mono text-[13px] ${acc.locked ? "text-[#b42318]" : "text-[#0a0a0a]"}`}>
                      {acc.target}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Cột phải: Bảng điều hướng phân quyền */}
        <aside className="enter-once rounded-2xl border border-black/12 bg-[#f2f2f2] p-7 lg:col-span-7">
          <div className="flex items-start justify-between gap-4 border-b border-black/12 pb-5">
            <div>
              <p className="font-mono text-[13px] text-[#595959]">
                Kiến trúc phân tầng · Next.js + FastAPI + Supabase
              </p>
              <h2 className="mt-1 text-[22px] font-medium tracking-[-0.025em]">
                Điều hướng và phân quyền 4 vai trò
              </h2>
            </div>
            <span className="rounded-md border border-black/24 bg-white px-2.5 py-1 font-mono text-[13px]">
              JWT HS256
            </span>
          </div>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="border-b border-black/24 text-left text-[13px] text-[#595959]">
                  <th className="pb-2.5 font-medium">Vai trò</th>
                  <th className="pb-2.5 font-medium">Phạm vi thao tác</th>
                  <th className="pb-2.5 text-right font-medium">Màn hình vào</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-black/12">
                {ROLE_ROUTES.map((r) => (
                  <tr key={r.role}>
                    <td className="py-3 pr-3 font-mono text-[13px] font-medium">{r.role}</td>
                    <td className="py-3 pr-3">{r.scope}</td>
                    <td className="py-3 text-right font-mono text-[13px]">{r.path}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="border-t-2 border-[#0a0a0a] pt-2.5">
              <div className="text-2xl font-medium tracking-tight">15 phút</div>
              <div className="mt-1 text-[13px] text-[#595959]">
                Giữ bàn đặt trước, quá giờ tự động giải phóng bàn trống
              </div>
            </div>
            <div className="border-t-2 border-[#0a0a0a] pt-2.5">
              <div className="text-2xl font-medium tracking-tight">Realtime</div>
              <div className="mt-1 text-[13px] text-[#595959]">
                Đồng bộ trạng thái bàn tức thời giữa Phục vụ và Thu ngân
              </div>
            </div>
            <div className="border-t-2 border-[#0a0a0a] pt-2.5">
              <div className="text-2xl font-medium tracking-tight">5 lần sai</div>
              <div className="mt-1 text-[13px] text-[#595959]">
                Khóa tạm tài khoản 5 phút để bảo vệ phiên làm việc
              </div>
            </div>
          </div>
        </aside>
      </main>
    </div>
  );
}
