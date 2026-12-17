/* Chạy tại frontend: node --test tests/m4/api.test.mjs
 * Chạy client TypeScript M4 thực với FastAPI/JWT thực trong process demo riêng.
 * Không cần trình duyệt, Supabase hay sửa cấu hình / session chung.
 */
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import net from "node:net";
import ts from "typescript";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";

const frontend = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const backend = path.resolve(frontend, "../backend");
const moduleCache = new Map();
let server, api, token, base;
let output = "";
function login() {
  loadTs(path.join(frontend, "src/lib/auth.ts")).saveSession(token, { vai_tro: "QUAN_LY" });
}

global.window = new EventTarget();
const localStore = new Map();
window.localStorage = {
  getItem: key => localStore.get(key) ?? null,
  setItem: (key, value) => localStore.set(key, value),
};

function loadTs(filename) {
  filename = path.resolve(filename);
  if (moduleCache.has(filename)) return moduleCache.get(filename).exports;
  const mod = { exports: {} };
  moduleCache.set(filename, mod);
  const source = ts.transpileModule(fs.readFileSync(filename, "utf8"), { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS, esModuleInterop: true, jsx: ts.JsxEmit.ReactJSX } }).outputText;
  const realRequire = createRequire(filename);
  const localRequire = name => {
    if (name.endsWith(".css")) return {};
    if (name.startsWith("@/") || name.startsWith(".")) {
      const resolved = name.startsWith("@/") ? path.join(frontend, "src", name.slice(2)) : path.resolve(path.dirname(filename), name);
      return loadTs(fs.existsSync(resolved + ".ts") ? resolved + ".ts" : resolved + ".tsx");
    }
    return realRequire(name);
  };
  new Function("require", "module", "exports", source)(localRequire, mod, mod.exports);
  return mod.exports;
}

before(async () => {
  const probe = net.createServer();
  await new Promise(resolve => probe.listen(0, "127.0.0.1", resolve));
  const port = probe.address().port;
  await new Promise(resolve => probe.close(resolve));
  base = `http://127.0.0.1:${port}/api/v1`;
  const python = process.env.M4_PYTHON ?? path.join(backend, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  server = spawn(python, ["-m", "app.modules.m4_billing_reports.demo", "--port", String(port)], {
    cwd: backend, env: { ...process.env, PYTHONIOENCODING: "utf-8" }, stdio: ["ignore", "pipe", "pipe"], windowsHide: true,
  });
  server.stdout.on("data", chunk => { output += chunk; token = output.match(/eyJ[A-Za-z0-9_.-]+/)?.[0]; });
  server.stderr.on("data", chunk => { output += chunk; });
  const deadline = Date.now() + 20000;
  let ready = false;
  while (Date.now() < deadline && server.exitCode === null) {
    if (token) {
      try { ready = (await fetch(`http://127.0.0.1:${port}/health`)).ok; } catch { /* Chờ server khởi động */ }
      if (ready) break;
    }
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  assert.ok(ready, "Backend demo chưa sẵn sàng. Kiểm tra Python/port và dependencies.");
  process.env.NEXT_PUBLIC_API_URL = base;
  delete process.env.NEXT_PUBLIC_SUPABASE_URL;
  delete process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  api = loadTs(path.join(frontend, "src/lib/m4/api.ts"));
  login();
});

after(async () => {
  if (server && server.exitCode === null) {
    const stopped = new Promise(resolve => server.once("exit", resolve));
    server.kill();
    await stopped;
  }
  localStore.clear();
  delete global.window;
});

test("M4 ignores stale demo tokens when using M1", async () => {
  global.sessionStorage = { getItem: () => "obsolete" };
  try {
    assert.ok((await api.m4Api("/billing/orders")).length);
  } finally {
    delete global.sessionStorage;
  }
});

test("client M4 gửi JWT và nhận đơn / tạm tính từ Backend", async () => {
  const orders = await api.m4Api("/billing/orders");
  assert.equal(orders.length, 3);
  const quote = await api.m4Api(`/billing/orders/${orders[0].ma_don}/quote`, api.post({}));
  assert.equal(quote.tien_mon, 335000);
  assert.equal(quote.tong_thanh_toan, 361800);
  const defaults = await api.m4Api("/billing/settings");
  assert.equal(defaults.vat_phan_tram, 8);
});

test("client hiển thị lỗi HTTP tiếng Việt và yêu cầu đăng nhập", async () => {
  localStore.clear();
  await assert.rejects(api.m4Api("/billing/orders"), error => error.status === 401 && /đăng nhập/.test(error.message));
  login();
  const order = (await api.m4Api("/billing/orders"))[0];
  await assert.rejects(api.m4Api(`/billing/orders/${order.ma_don}/quote`, api.post({ vat_phan_tram: 101 })), error => error.status === 422 && /không hợp lệ/.test(error.message));
});

test("client thanh toán, đọc hóa đơn và đối chiếu ca / báo cáo", async () => {
  const before = await api.m4Api("/reports/summary");
  const beforeShift = await api.m4Api("/billing/shifts/current");
  const order = (await api.m4Api("/billing/orders"))[0];
  const quote = await api.m4Api(`/billing/orders/${order.ma_don}/quote`, api.post({ gia_tri_giam: 15000 }));
  const body = { gia_tri_giam: 15000, phuong_thuc: "TIEN_MAT", tien_khach_dua: 500000, tong_du_kien: quote.tong_thanh_toan, phien_ban: quote.phien_ban };
  const invoice = await api.m4Api(`/billing/orders/${order.ma_don}/pay`, api.post(body));
  assert.equal(invoice.tien_thua, 154400);
  const detail = await api.m4Api(`/billing/invoices/${invoice.ma_hoa_don}`);
  assert.deepEqual(detail, invoice);
  assert.equal((await api.m4Api(`/billing/invoices?${api.query({ q: invoice.so_hoa_don, phuong_thuc: "TIEN_MAT" })}`)).length, 1);
  const after = await api.m4Api("/reports/summary");
  const afterShift = await api.m4Api("/billing/shifts/current");
  assert.equal(after.tong_doanh_thu, before.tong_doanh_thu + quote.tong_thanh_toan);
  assert.equal(afterShift.tien_du_kien, beforeShift.tien_du_kien + quote.tong_thanh_toan);
  assert.equal((await api.m4Api("/billing/orders")).length, 2);
  await assert.rejects(api.m4Api(`/billing/orders/${order.ma_don}/pay`, api.post(body)), error => error.status === 409);
});

test("client QR giả lập, chặn chốt ca còn đơn và chốt ca sau xử lý hết", async () => {
  const shift = await api.m4Api("/billing/shifts/current");
  await assert.rejects(api.m4Api(`/billing/shifts/${shift.ca.ma_ca}/close`, api.post({ tien_thuc_te: 0 })), error => error.status === 409);
  for (const order of await api.m4Api("/billing/orders")) {
    const quote = await api.m4Api(`/billing/orders/${order.ma_don}/quote`, api.post({}));
    const paid = await api.m4Api(`/billing/orders/${order.ma_don}/pay`, api.post({ phuong_thuc: "CHUYEN_KHOAN_QR", da_nhan_tien_qr: true, tong_du_kien: quote.tong_thanh_toan, phien_ban: quote.phien_ban }));
    assert.equal(paid.phuong_thuc, "CHUYEN_KHOAN_QR");
  }
  const summary = await api.m4Api("/billing/shifts/current");
  const closed = await api.m4Api(`/billing/shifts/${summary.ca.ma_ca}/close`, api.post({ tien_thuc_te: summary.tien_du_kien + 10000, ghi_chu: "Kiểm thử client" }));
  assert.equal(closed.chenh_lech, 10000);
  assert.equal(await api.m4Api("/billing/shifts/current"), null);
  const opened = await api.m4Api("/billing/shifts", api.post({ tien_dau_ca: 100000 }));
  assert.equal(opened.tien_du_kien, 100000);
});

test("client báo lỗi mạng và tôn trọng hủy yêu cầu", async () => {
  const savedFetch = global.fetch;
  try {
    global.fetch = async () => { throw new TypeError("Network failure"); };
    await assert.rejects(api.m4Api("/billing/orders"), /Không kết nối được Backend/);
  } finally { global.fetch = savedFetch; }
  const controller = new AbortController(); controller.abort();
  await assert.rejects(api.m4Api("/billing/orders", { signal: controller.signal }), error => error.name === "AbortError");
});

test("phiếu tạm tính render đủ đợt gọi, món hủy và tổng tiền Backend", async () => {
  const invoice = (await api.m4Api("/billing/invoices"))[0];
  const { PrintableReceipt } = loadTs(path.join(frontend, "src/components/m4/shared.tsx"));
  const markup = renderToStaticMarkup(React.createElement(PrintableReceipt, { data: { order: invoice.don, quote: invoice.tam_tinh } }));
  assert.match(markup, /PHIẾU TẠM TÍNH/);
  assert.match(markup, /Chưa xác nhận thanh toán/);
  assert.match(markup, /Đợt gọi 1/); assert.match(markup, /Đợt gọi 2/);
  assert.match(markup, /Đã hủy/); assert.match(markup, /Không tính tiền/);
  assert.match(markup, /m4-print/);
  assert.doesNotMatch(markup, /<aside|<button/);
});

test("hóa đơn in render mã, thu ngân, phương thức và tiền thừa", async () => {
  const invoice = (await api.m4Api("/billing/invoices?phuong_thuc=TIEN_MAT"))[0];
  const { PrintableReceipt, vnd } = loadTs(path.join(frontend, "src/components/m4/shared.tsx"));
  const markup = renderToStaticMarkup(React.createElement(PrintableReceipt, { data: { order: invoice.don, quote: invoice.tam_tinh, invoice } }));
  assert.match(markup, /HÓA ĐƠN THANH TOÁN/);
  assert.ok(markup.includes(invoice.so_hoa_don)); assert.ok(markup.includes(invoice.ten_thu_ngan));
  assert.ok(markup.includes(vnd(invoice.tam_tinh.tong_thanh_toan)));
  assert.ok(markup.includes(vnd(invoice.tien_thua)));
  assert.match(markup, /Tiền thừa trả khách/);
  assert.match(markup, /KHÔNG PHẢI HÓA ĐƠN THUẾ/);
});
