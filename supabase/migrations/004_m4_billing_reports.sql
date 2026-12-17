-- DỰ THẢO M4 — CHƯA CHẠY LÊN SUPABASE. Chỉ sở hữu hai bảng của Gói D.
-- Cần 000_shared_enums.sql và 001_m1_tables_auth.sql trước khi áp dụng.
-- TODO NHÓM: M2 chưa có migration. ma_don giữ UUID UNIQUE, CHƯA có FK.
-- Khi M2 chốt tên bảng/cột PK, bổ sung FK ma_don bằng migration M4 tiếp theo.
-- Không tự tạo don_phuc_vu/chi_tiet_order, không sửa bảng M1/M2/M3.
-- TODO NHÓM: transaction thanh toán PostgreSQL phải khóa đơn và ca, ghi hoa_don,
-- gọi hợp đồng đóng đơn M2 và fn_m1_set_table_status(...,'TRONG') cùng transaction.
-- Không triển khai ghi Supabase cho đến khi thống nhất các hợp đồng đó.
-- Snapshot JSONB lưu tên/giá/đợt/nhóm/món hủy tại lúc trả tiền: không cần thêm
-- bảng chi tiết và không phụ thuộc giá menu M3 thay đổi sau khi xuất hóa đơn.

BEGIN;

CREATE TABLE public.ca_lam_viec (
    ma_ca UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_nv UUID NOT NULL REFERENCES public.nhan_vien(ma_nv) ON DELETE RESTRICT,
    ten_thu_ngan VARCHAR(150) NOT NULL,
    bat_dau TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ket_thuc TIMESTAMPTZ,
    tien_dau_ca NUMERIC(16,0) NOT NULL CHECK (tien_dau_ca BETWEEN 0 AND 1000000000000),
    tien_thuc_te NUMERIC(16,0) CHECK (tien_thuc_te BETWEEN 0 AND 1000000000000),
    ghi_chu VARCHAR(500) NOT NULL DEFAULT '',
    UNIQUE (ma_ca, ma_nv),
    CHECK (ket_thuc IS NULL OR ket_thuc >= bat_dau),
    CHECK ((ket_thuc IS NULL AND tien_thuc_te IS NULL) OR
           (ket_thuc IS NOT NULL AND tien_thuc_te IS NOT NULL))
);
CREATE UNIQUE INDEX uq_m4_ca_dang_mo ON public.ca_lam_viec(ma_nv) WHERE ket_thuc IS NULL;

CREATE TABLE public.hoa_don (
    ma_hoa_don UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    so_hoa_don VARCHAR(80) NOT NULL UNIQUE,
    ma_don UUID NOT NULL UNIQUE, -- TODO FK tới PK đơn phục vụ M2 khi nhóm xác nhận.
    ma_ca UUID NOT NULL,
    ma_nv UUID NOT NULL REFERENCES public.nhan_vien(ma_nv) ON DELETE RESTRICT,
    ten_thu_ngan VARCHAR(150) NOT NULL,
    ma_ban UUID NOT NULL REFERENCES public.ban(ma_ban) ON DELETE RESTRICT,
    thoi_gian TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    phuong_thuc payment_method NOT NULL,
    trang_thai order_status NOT NULL DEFAULT 'DA_THANH_TOAN' CHECK (trang_thai = 'DA_THANH_TOAN'),
    tien_mon NUMERIC(16,0) NOT NULL CHECK (tien_mon >= 0),
    loai_giam_gia VARCHAR(12) NOT NULL CHECK (loai_giam_gia IN ('SO_TIEN','PHAN_TRAM')),
    gia_tri_giam NUMERIC(18,4) NOT NULL CHECK (gia_tri_giam BETWEEN 0 AND 1000000000000),
    tien_giam NUMERIC(16,0) NOT NULL CHECK (tien_giam BETWEEN 0 AND tien_mon),
    sau_giam_gia NUMERIC(16,0) NOT NULL CHECK (sau_giam_gia = tien_mon - tien_giam),
    vat_phan_tram NUMERIC(7,4) NOT NULL CHECK (vat_phan_tram BETWEEN 0 AND 100),
    tien_vat NUMERIC(16,0) NOT NULL CHECK (tien_vat = ROUND(sau_giam_gia * vat_phan_tram / 100)),
    tong_thanh_toan NUMERIC(16,0) NOT NULL CHECK (tong_thanh_toan = sau_giam_gia + tien_vat),
    tien_khach_dua NUMERIC(16,0) CHECK (tien_khach_dua BETWEEN 0 AND 1000000000000),
    tien_thua NUMERIC(16,0) NOT NULL CHECK (tien_thua >= 0),
    don_snapshot JSONB NOT NULL CHECK (jsonb_typeof(don_snapshot) = 'object'),
    FOREIGN KEY (ma_ca, ma_nv) REFERENCES public.ca_lam_viec(ma_ca, ma_nv) ON DELETE RESTRICT,
    CHECK ((loai_giam_gia = 'PHAN_TRAM' AND gia_tri_giam <= 100
            AND tien_giam = ROUND(tien_mon * gia_tri_giam / 100)) OR
           (loai_giam_gia = 'SO_TIEN' AND gia_tri_giam = TRUNC(gia_tri_giam) AND tien_giam = gia_tri_giam)),
    CHECK ((phuong_thuc = 'TIEN_MAT' AND tien_khach_dua IS NOT NULL
            AND tien_khach_dua >= tong_thanh_toan AND tien_thua = tien_khach_dua - tong_thanh_toan)
           OR (phuong_thuc = 'CHUYEN_KHOAN_QR' AND tien_khach_dua IS NULL AND tien_thua = 0))
);
CREATE INDEX idx_m4_hd_thoi_gian ON public.hoa_don(thoi_gian DESC);
CREATE INDEX idx_m4_hd_ca ON public.hoa_don(ma_ca, phuong_thuc);
CREATE INDEX idx_m4_hd_ban ON public.hoa_don(ma_ban, thoi_gian DESC);

ALTER TABLE public.ca_lam_viec ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.hoa_don ENABLE ROW LEVEL SECURITY;
CREATE POLICY m4_read_ca ON public.ca_lam_viec FOR SELECT TO authenticated
    USING (public.fn_current_user_role() IN ('THU_NGAN','QUAN_LY'));
CREATE POLICY m4_read_hd ON public.hoa_don FOR SELECT TO authenticated
    USING (public.fn_current_user_role() IN ('THU_NGAN','QUAN_LY'));
-- Chưa mở policy INSERT/UPDATE/DELETE từ client. Backend/RPC tương lai cần tự
-- kiểm tra quyền và tính nguyên tử; không ghi trực tiếp hóa đơn từ trình duyệt.

COMMIT;
