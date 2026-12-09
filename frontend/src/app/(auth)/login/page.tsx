import Link from "next/link";

export default function LoginPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-xl font-bold text-slate-900">
          Đăng nhập Hệ thống Nhà hàng Bia hơi
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Nhóm 11 — MI3120 (Khung Module 1 — Gói A)
        </p>
        <div className="mt-5 space-y-3 text-sm text-slate-600">
          <p>
            Form đăng nhập Supabase Auth sẽ được hoàn thiện chi tiết ở Giai đoạn 3.
          </p>
          <Link
            href="/tables"
            className="inline-flex w-full items-center justify-center rounded-lg bg-amber-500 px-4 py-2.5 font-semibold text-white hover:bg-amber-600"
          >
            Vào Sơ đồ bàn
          </Link>
        </div>
      </div>
    </div>
  );
}
