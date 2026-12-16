"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ShieldAlert, UserPlus } from "lucide-react";
import { ApiError } from "@/lib/apiClient";
import { ROLE_LABELS, type StaffProfile, type UserRole } from "@/lib/auth";
import { createStaff, fetchStaffList, updateStaff } from "@/lib/m1Api";

const ALL_ROLES: UserRole[] = ["PHUC_VU", "BEP_QUAY_BIA", "THU_NGAN", "QUAN_LY"];

export default function StaffPage() {
  const [staff, setStaff] = useState<StaffProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Form tạo nhân viên
  const [hoTen, setHoTen] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("123456");
  const [vaiTro, setVaiTro] = useState<UserRole>("PHUC_VU");
  const [sdt, setSdt] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadStaff = useCallback(async () => {
    try {
      const list = await fetchStaffList();
      setError(null);
      setForbidden(false);
      setStaff(list);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
        setForbidden(true);
        setError(err.message);
      } else {
        setError(err instanceof Error ? err.message : "Không thể tải danh sách nhân viên.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetchStaffList()
      .then((list) => {
        if (cancelled) return;
        setError(null);
        setForbidden(false);
        setStaff(list);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
          setForbidden(true);
          setError(err.message);
        } else {
          setError(err instanceof Error ? err.message : "Không thể tải danh sách nhân viên.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      await createStaff({
        ho_ten: hoTen.trim(),
        ten_dang_nhap: username.trim(),
        mat_khau: password,
        vai_tro: vaiTro,
        so_dien_thoai: sdt.trim() || undefined,
      });
      setHoTen("");
      setUsername("");
      setSdt("");
      setNotice("Đã tạo tài khoản nhân viên mới.");
      await loadStaff();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo nhân viên.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRoleChange(item: StaffProfile, nextRole: UserRole) {
    setError(null);
    setNotice(null);
    try {
      await updateStaff(item.ma_nv, { vai_tro: nextRole });
      setNotice(`Đã đổi vai trò ${item.ten_dang_nhap} → ${ROLE_LABELS[nextRole]}.`);
      await loadStaff();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể đổi vai trò.");
    }
  }

  async function handleToggleActive(item: StaffProfile) {
    setError(null);
    setNotice(null);
    try {
      await updateStaff(item.ma_nv, { trang_thai: !item.trang_thai });
      setNotice(
        !item.trang_thai
          ? `Đã mở khóa tài khoản ${item.ten_dang_nhap}.`
          : `Đã vô hiệu hóa tài khoản ${item.ten_dang_nhap}.`
      );
      await loadStaff();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể cập nhật trạng thái tài khoản.");
    }
  }

  if (forbidden) {
    return (
      <div className="enter-once rounded-2xl border border-[#b42318]/25 bg-[#fef3f2] p-8 max-w-xl">
        <div className="flex items-center gap-3 text-[#b42318]">
          <ShieldAlert className="h-6 w-6" />
          <h1 className="text-xl font-semibold">Chỉ Quản lý mới có quyền truy cập trang Nhân viên</h1>
        </div>
        <p className="mt-2 text-sm text-[#0a0a0a]">
          {error || "Hãy đăng nhập bằng tài khoản có vai trò QUAN_LY (ví dụ: quanly01) để quản trị nhân sự."}
        </p>
        <div className="mt-5 flex gap-3">
          <Link
            href="/login"
            className="inline-flex h-11 items-center rounded-lg bg-[#d92b21] px-4 text-sm font-medium text-white hover:bg-[#b82219]"
          >
            Đổi tài khoản Quản lý
          </Link>
          <Link
            href="/tables"
            className="inline-flex h-11 items-center rounded-lg border border-black/24 bg-white px-4 text-sm font-medium hover:bg-[#f2f2f2]"
          >
            Về Sơ đồ bàn
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="enter-once space-y-8">
      <div className="border-b border-black/12 pb-6">
        <p className="font-mono text-[13px] text-[#595959]">Module 1 · UC01 · Quản trị phân quyền (QUAN_LY)</p>
        <h1 className="mt-1 text-3xl font-medium tracking-[-0.03em]">Quản lý nhân viên &amp; phân quyền</h1>
      </div>

      {error && (
        <div className="rounded-lg border border-[#b42318]/25 bg-[#fef3f2] px-4 py-3 text-sm text-[#b42318]">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-lg border border-[#136f3a]/25 bg-[#eef8f2] px-4 py-3 text-sm text-[#136f3a]">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
        {/* Form tạo nhân viên */}
        <section className="rounded-2xl border border-black/12 bg-[#f2f2f2] p-6 lg:col-span-4">
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <UserPlus className="h-5 w-5 text-[#d92b21]" />
            Cấp tài khoản nhân viên
          </h2>
          <form onSubmit={handleCreate} className="mt-5 space-y-4">
            <div>
              <label htmlFor="st-name" className="mb-1 block text-sm font-medium">
                Họ và tên
              </label>
              <input
                id="st-name"
                required
                value={hoTen}
                onChange={(e) => setHoTen(e.target.value)}
                placeholder="Ví dụ: Lê Văn An"
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>
            <div>
              <label htmlFor="st-user" className="mb-1 block text-sm font-medium">
                Tên đăng nhập
              </label>
              <input
                id="st-user"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Ví dụ: phucvu02"
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>
            <div>
              <label htmlFor="st-pass" className="mb-1 block text-sm font-medium">
                Mật khẩu khởi tạo
              </label>
              <input
                id="st-pass"
                type="password"
                minLength={6}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>
            <div>
              <label htmlFor="st-role" className="mb-1 block text-sm font-medium">
                Vai trò hệ thống
              </label>
              <select
                id="st-role"
                value={vaiTro}
                onChange={(e) => setVaiTro(e.target.value as UserRole)}
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              >
                {ALL_ROLES.map((r) => (
                  <option key={r} value={r}>
                    {ROLE_LABELS[r]} ({r})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="st-phone" className="mb-1 block text-sm font-medium">
                Số điện thoại
              </label>
              <input
                id="st-phone"
                type="tel"
                value={sdt}
                onChange={(e) => setSdt(e.target.value)}
                placeholder="Ví dụ: 0912345678"
                className="h-12 w-full rounded-lg border border-black/24 bg-white px-3 text-base"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="h-12 w-full rounded-lg bg-[#d92b21] px-4 text-base font-medium text-white hover:bg-[#b82219] disabled:opacity-60"
            >
              {submitting ? "Đang tạo..." : "Tạo nhân viên mới"}
            </button>
          </form>
        </section>

        {/* Bảng danh sách nhân viên */}
        <section className="overflow-x-auto rounded-xl border border-black/12 bg-white lg:col-span-8">
          {loading ? (
            <p className="p-6 text-sm text-[#595959]">Đang tải danh sách nhân viên...</p>
          ) : (
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-black/20 bg-[#f2f2f2] text-[13px] text-[#595959]">
                  <th className="px-4 py-3 font-medium">Họ tên</th>
                  <th className="px-4 py-3 font-medium">Tên đăng nhập</th>
                  <th className="px-4 py-3 font-medium">Vai trò</th>
                  <th className="px-4 py-3 font-medium">Trạng thái</th>
                  <th className="px-4 py-3 text-right font-medium">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-black/12">
                {staff.map((item) => (
                  <tr key={item.ma_nv}>
                    <td className="px-4 py-3.5">
                      <div className="font-medium text-[#0a0a0a]">{item.ho_ten}</div>
                      {item.so_dien_thoai && (
                        <div className="font-mono text-xs text-[#595959]">{item.so_dien_thoai}</div>
                      )}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-[13px]">{item.ten_dang_nhap}</td>
                    <td className="px-4 py-3.5">
                      <select
                        aria-label={`Vai trò của ${item.ho_ten}`}
                        value={item.vai_tro}
                        onChange={(e) => void handleRoleChange(item, e.target.value as UserRole)}
                        className="h-11 rounded-lg border border-black/20 bg-white px-2.5 text-sm"
                      >
                        {ALL_ROLES.map((r) => (
                          <option key={r} value={r}>
                            {ROLE_LABELS[r]}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-3.5">
                      <span
                        className={`inline-block rounded-md border px-2.5 py-1 text-xs font-medium ${
                          item.trang_thai
                            ? "border-[#136f3a]/30 bg-[#eef8f2] text-[#136f3a]"
                            : "border-[#b42318]/30 bg-[#fef3f2] text-[#b42318]"
                        }`}
                      >
                        {item.trang_thai ? "Hoạt động" : "Đã khóa"}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => void handleToggleActive(item)}
                        className="min-h-[44px] rounded-lg border border-black/24 px-3.5 text-sm font-medium hover:bg-[#f2f2f2]"
                      >
                        {item.trang_thai ? "Khóa" : "Mở khóa"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </div>
  );
}
