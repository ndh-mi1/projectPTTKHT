import type { Metadata } from "next";
import { JetBrains_Mono, Schibsted_Grotesk } from "next/font/google";
import "./globals.css";

const schibsted = Schibsted_Grotesk({
  variable: "--font-schibsted",
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600", "700"],
});

const jetbrainsMono = JetBrains_Mono({
  variable: "--font-jetbrains",
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "Bia Hơi POS — Quản lý Phục vụ Bàn Nhà hàng",
  description:
    "Hệ thống thông tin quản lý phục vụ bàn tại nhà hàng bia hơi — Nhóm 11 MI3120.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="vi"
      data-type="software"
      data-radius="soft"
      className={`${schibsted.variable} ${jetbrainsMono.variable} h-full antialiased`}
    >
      <body className="min-h-full bg-white text-[#0a0a0a] flex flex-col">
        {children}
      </body>
    </html>
  );
}
