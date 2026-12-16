"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  CalendarClock,
  ChefHat,
  ClipboardList,
  CreditCard,
  LayoutGrid,
  LogOut,
  Menu,
  PieChart,
  Users,
  UtensilsCrossed,
  X,
} from "lucide-react";
import { clearSession, ROLE_LABELS, useStoredUser } from "@/lib/auth";

type NavItem = {
  href: string;
  label: string;
  moduleTag: string;
  managerOnly?: boolean;
  icon: React.ComponentType<{ className?: string }>;
};

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "M1 · Bàn & Đặt bàn",
    items: [
      { href: "/tables", label: "Sơ đồ bàn", moduleTag: "M1", icon: LayoutGrid },
      { href: "/reservations", label: "Đặt bàn trước", moduleTag: "M1", icon: CalendarClock },
      { href: "/staff", label: "Nhân viên", moduleTag: "M1", managerOnly: true, icon: Users },
    ],
  },
  {
    title: "M2 · Phục vụ bàn",
    items: [
      { href: "/service", label: "Gọi món & Chuyển/Gộp", moduleTag: "M2", icon: ClipboardList },
    ],
  },
  {
    title: "M3 · Thực đơn & Bếp",
    items: [
      { href: "/menu", label: "Quản lý thực đơn", moduleTag: "M3", icon: UtensilsCrossed },
      { href: "/kds", label: "Bếp / Quầy bia", moduleTag: "M3", icon: ChefHat },
    ],
  },
  {
    title: "M4 · Thu ngân & Báo cáo",
    items: [
      { href: "/cashier", label: "Thu ngân & Hóa đơn", moduleTag: "M4", icon: CreditCard },
      { href: "/reports", label: "Doanh thu & Thống kê", moduleTag: "M4", icon: PieChart },
    ],
  },
];

function BrandMark() {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="2" y="3" width="20" height="4.5" rx="1.5" fill="#0a0a0a" />
      <rect x="2" y="10" width="13" height="4.5" rx="1.5" fill="#0a0a0a" />
      <rect x="17" y="10" width="5" height="11" rx="1.5" fill="#d92b21" />
      <rect x="2" y="17" width="13" height="4" rx="1.5" fill="#0a0a0a" />
    </svg>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const user = useStoredUser();
  const [mobileOpen, setMobileOpen] = useState(false);

  function handleLogout() {
    clearSession();
    router.push("/login");
  }

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-white">
      <div>
        <div className="flex h-16 items-center justify-between border-b border-black/12 px-5">
          <Link href="/tables" className="flex items-center gap-2.5 no-underline">
            <BrandMark />
            <div>
              <p className="text-base font-semibold leading-tight tracking-tight text-[#0a0a0a]">
                Bia Hơi POS
              </p>
              <p className="font-mono text-[11px] text-[#595959]">Nhóm 11 · MI3120</p>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Đóng menu"
            className="flex h-11 w-11 items-center justify-center rounded-lg text-[#595959] hover:bg-[#f2f2f2] lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-5 overflow-y-auto px-3 py-5" aria-label="Điều hướng phân hệ">
          {NAV_GROUPS.map((group) => {
            const visibleItems = group.items.filter(
              (item) => !item.managerOnly || !user || user.vai_tro === "QUAN_LY"
            );
            if (visibleItems.length === 0) return null;
            return (
              <div key={group.title}>
                <p className="mb-1.5 px-2.5 font-mono text-[12px] font-medium text-[#595959]">
                  {group.title}
                </p>
                <div className="space-y-1">
                  {visibleItems.map((item) => {
                    const Icon = item.icon;
                    const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setMobileOpen(false)}
                        aria-current={active ? "page" : undefined}
                        className={`flex min-h-[44px] items-center justify-between rounded-lg px-3 py-2 text-[14px] font-medium transition-colors ${
                          active
                            ? "border-l-2 border-[#d92b21] bg-[#f2f2f2] text-[#0a0a0a]"
                            : "text-[#595959] hover:bg-[#f2f2f2] hover:text-[#0a0a0a]"
                        }`}
                      >
                        <span className="flex items-center gap-2.5">
                          <Icon className={`h-4 w-4 ${active ? "text-[#d92b21]" : ""}`} />
                          {item.label}
                        </span>
                        <span className="font-mono text-[11px] text-[#595959]">
                          {item.moduleTag}
                        </span>
                      </Link>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-black/12 p-3 space-y-2">
        {user ? (
          <div className="rounded-lg bg-[#f2f2f2] px-3 py-2.5">
            <p className="text-sm font-medium text-[#0a0a0a] truncate">{user.ho_ten}</p>
            <p className="font-mono text-[12px] text-[#595959]">
              {user.ten_dang_nhap} · {ROLE_LABELS[user.vai_tro]}
            </p>
          </div>
        ) : (
          <div className="rounded-lg bg-[#f2f2f2] px-3 py-2">
            <p className="text-xs text-[#595959]">Chưa đăng nhập phiên ca</p>
          </div>
        )}

        {user ? (
          <button
            type="button"
            onClick={handleLogout}
            className="flex min-h-[44px] w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium text-[#0a0a0a] hover:bg-[#f2f2f2] transition-colors"
          >
            <LogOut className="h-4 w-4 text-[#d92b21]" />
            Đăng xuất ca
          </button>
        ) : (
          <Link
            href="/login"
            className="flex min-h-[44px] w-full items-center gap-2.5 rounded-lg bg-[#d92b21] px-3 py-2 text-sm font-medium text-white hover:bg-[#b82219] transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Đăng nhập hệ thống
          </Link>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-white text-[#0a0a0a]">
      {/* Mobile Header */}
      <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-black/12 bg-white px-4 lg:hidden">
        <Link href="/tables" className="flex items-center gap-2 font-semibold text-[#0a0a0a]">
          <BrandMark />
          <span>Bia Hơi POS</span>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-expanded={mobileOpen}
          aria-label="Mở menu điều hướng"
          className="flex h-11 w-11 items-center justify-center rounded-lg border border-black/20 text-[#0a0a0a]"
        >
          <Menu className="h-5 w-5" />
        </button>
      </header>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/30"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-72 max-w-[85vw] border-r border-black/12 bg-white">
            {sidebarContent}
          </aside>
        </div>
      )}

      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 border-r border-black/12 bg-white lg:block">
          <div className="sticky top-0 h-screen">{sidebarContent}</div>
        </aside>
        <main className="min-w-0 flex-1 bg-white px-5 py-6 sm:px-8 lg:px-10 lg:py-8">
          <div className="mx-auto max-w-[1200px]">{children}</div>
        </main>
      </div>
    </div>
  );
}
