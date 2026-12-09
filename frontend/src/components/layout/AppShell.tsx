"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Beer,
  CalendarClock,
  ChefHat,
  ClipboardList,
  CreditCard,
  LayoutGrid,
  LogOut,
  PieChart,
  Users,
  UtensilsCrossed,
} from "lucide-react";

type NavItem = {
  href: string;
  label: string;
  moduleTag: string;
  icon: React.ComponentType<{ className?: string }>;
};

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "M1 — Bàn & Đặt bàn",
    items: [
      { href: "/tables", label: "Sơ đồ bàn", moduleTag: "M1", icon: LayoutGrid },
      { href: "/reservations", label: "Đặt bàn trước", moduleTag: "M1", icon: CalendarClock },
      { href: "/staff", label: "Nhân viên", moduleTag: "M1", icon: Users },
    ],
  },
  {
    title: "M2 — Phục vụ bàn",
    items: [
      { href: "/service", label: "Gọi món & Chuyển/Gộp", moduleTag: "M2", icon: ClipboardList },
    ],
  },
  {
    title: "M3 — Thực đơn & Bếp/Quầy",
    items: [
      { href: "/menu", label: "Quản lý thực đơn", moduleTag: "M3", icon: UtensilsCrossed },
      { href: "/kds", label: "Màn hình Bếp / Quầy bia", moduleTag: "M3", icon: ChefHat },
    ],
  },
  {
    title: "M4 — Thu ngân & Báo cáo",
    items: [
      { href: "/cashier", label: "Thu ngân & Hóa đơn", moduleTag: "M4", icon: CreditCard },
      { href: "/reports", label: "Doanh thu & Thống kê", moduleTag: "M4", icon: PieChart },
    ],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <aside className="flex w-64 flex-col border-r border-slate-200 bg-white">
        <div className="flex items-center gap-2.5 border-b border-slate-200 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-500 text-white">
            <Beer className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold leading-tight text-slate-900">
              Bia Hơi POS
            </p>
            <p className="text-xs text-slate-500">Nhóm 11 — MI3120</p>
          </div>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.title}>
              <p className="mb-1.5 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                {group.title}
              </p>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={`flex items-center justify-between rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                        active
                          ? "bg-amber-50 text-amber-800"
                          : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                      }`}
                    >
                      <span className="flex items-center gap-2.5">
                        <Icon className="h-4 w-4" />
                        {item.label}
                      </span>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-500">
                        {item.moduleTag}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-slate-200 p-3">
          <Link
            href="/login"
            className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-slate-900"
          >
            <LogOut className="h-4 w-4" />
            Đăng nhập / Đổi tài khoản
          </Link>
        </div>
      </aside>

      <main className="flex-1 p-6">{children}</main>
    </div>
  );
}
