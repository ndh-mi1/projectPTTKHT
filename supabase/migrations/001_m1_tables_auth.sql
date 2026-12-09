-- ============================================================================
-- Migration 001: Module 1 — Khu vực, Bàn, Đặt bàn & Tài khoản (Role A)
-- Single-Writer Tables: nhan_vien, khu_vuc, ban, khach_hang, dat_ban
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Bảng Nhân viên (liên kết 1-1 với Supabase auth.users)
CREATE TABLE IF NOT EXISTS public.nhan_vien (
    ma_nv           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    auth_user_id    UUID UNIQUE REFERENCES auth.users(id) ON DELETE SET NULL,
    ho_ten          VARCHAR(100) NOT NULL,
    ten_dang_nhap   VARCHAR(50) NOT NULL UNIQUE,
    vai_tro         user_role NOT NULL DEFAULT 'PHUC_VU',
    so_dien_thoai   VARCHAR(15),
    trang_thai      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Bảng Khu vực (Sân vườn, Trong nhà, Phòng VIP...)
CREATE TABLE IF NOT EXISTS public.khu_vuc (
    ma_khu_vuc      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ten_khu_vuc     VARCHAR(80) NOT NULL UNIQUE,
    mo_ta           TEXT,
    thu_tu          INT NOT NULL DEFAULT 1 CHECK (thu_tu >= 1),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Bảng Bàn
CREATE TABLE IF NOT EXISTS public.ban (
    ma_ban          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    so_ban          VARCHAR(20) NOT NULL UNIQUE,
    suc_chua        INT NOT NULL CHECK (suc_chua > 0),
    trang_thai      table_status NOT NULL DEFAULT 'TRONG',
    ma_khu_vuc      UUID NOT NULL REFERENCES public.khu_vuc(ma_khu_vuc) ON DELETE RESTRICT,
    ghi_chu         TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Bảng Khách hàng (phục vụ đặt bàn & khách quen)
CREATE TABLE IF NOT EXISTS public.khach_hang (
    ma_kh           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ten_kh          VARCHAR(100) NOT NULL,
    so_dien_thoai   VARCHAR(15) NOT NULL UNIQUE,
    ghi_chu         TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Bảng Đặt bàn
CREATE TABLE IF NOT EXISTS public.dat_ban (
    ma_dat_ban      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_ban          UUID NOT NULL REFERENCES public.ban(ma_ban) ON DELETE RESTRICT,
    ma_kh           UUID NOT NULL REFERENCES public.khach_hang(ma_kh) ON DELETE RESTRICT,
    ma_nv           UUID REFERENCES public.nhan_vien(ma_nv) ON DELETE SET NULL,
    thoi_gian_den   TIMESTAMPTZ NOT NULL,
    so_khach        INT NOT NULL CHECK (so_khach > 0),
    trang_thai      reservation_status NOT NULL DEFAULT 'CHO_DEN',
    ghi_chu         TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- Chỉ mục (Indexes) phục vụ truy vấn thực tế
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_ban_khu_vuc_trang_thai
    ON public.ban (ma_khu_vuc, trang_thai);

CREATE INDEX IF NOT EXISTS idx_dat_ban_thoi_gian
    ON public.dat_ban (thoi_gian_den, trang_thai);

CREATE INDEX IF NOT EXISTS idx_dat_ban_ma_ban
    ON public.dat_ban (ma_ban, trang_thai);

-- ============================================================================
-- Hợp đồng PL/pgSQL RPC cho Module M2 & M4 gọi (không sửa trực tiếp bảng M1)
-- ============================================================================
CREATE OR REPLACE FUNCTION public.fn_m1_set_table_status(
    p_ban_ids UUID[],
    p_status  table_status
)
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF p_ban_ids IS NULL OR array_length(p_ban_ids, 1) IS NULL THEN
        RAISE EXCEPTION 'Danh sách mã bàn không được rỗng';
    END IF;

    UPDATE public.ban
    SET trang_thai = p_status,
        updated_at = NOW()
    WHERE ma_ban = ANY(p_ban_ids);
END;
$$;

-- Tự động chuyển các phiếu đặt bàn quá hạn 15 phút sang QUA_GIO và trả bàn về TRONG
CREATE OR REPLACE FUNCTION public.fn_m1_expire_overdue_reservations()
RETURNS INT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_count INT := 0;
BEGIN
    WITH expired AS (
        UPDATE public.dat_ban
        SET trang_thai = 'QUA_GIO',
            updated_at = NOW()
        WHERE trang_thai = 'CHO_DEN'
          AND thoi_gian_den < NOW() - INTERVAL '15 minutes'
        RETURNING ma_ban
    )
    UPDATE public.ban b
    SET trang_thai = 'TRONG',
        updated_at = NOW()
    FROM expired e
    WHERE b.ma_ban = e.ma_ban
      AND b.trang_thai = 'DA_DAT';

    GET DIAGNOSTICS v_count = ROW_COUNT;
    RETURN v_count;
END;
$$;

-- ============================================================================
-- Row Level Security (RLS) & Supabase Realtime
-- ============================================================================
ALTER TABLE public.nhan_vien ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.khu_vuc ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ban ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.khach_hang ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.dat_ban ENABLE ROW LEVEL SECURITY;

-- Hàm helper đọc vai trò hiện tại của user đăng nhập
CREATE OR REPLACE FUNCTION public.fn_current_user_role()
RETURNS user_role
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT vai_tro
    FROM public.nhan_vien
    WHERE auth_user_id = auth.uid() AND trang_thai = TRUE
    LIMIT 1;
$$;

-- Chính sách đọc: mọi nhân viên đang hoạt động đều xem được sơ đồ bàn, khu vực, đặt bàn
CREATE POLICY "m1_read_khu_vuc" ON public.khu_vuc
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m1_read_ban" ON public.ban
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m1_read_khach_hang" ON public.khach_hang
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m1_read_dat_ban" ON public.dat_ban
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m1_read_nhan_vien" ON public.nhan_vien
    FOR SELECT TO authenticated
    USING (auth_user_id = auth.uid() OR public.fn_current_user_role() = 'QUAN_LY');

-- Chính sách ghi:
CREATE POLICY "m1_manage_khu_vuc" ON public.khu_vuc
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() = 'QUAN_LY')
    WITH CHECK (public.fn_current_user_role() = 'QUAN_LY');

CREATE POLICY "m1_manage_nhan_vien" ON public.nhan_vien
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() = 'QUAN_LY')
    WITH CHECK (public.fn_current_user_role() = 'QUAN_LY');

CREATE POLICY "m1_write_ban" ON public.ban
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'))
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'));

CREATE POLICY "m1_write_khach_hang" ON public.khach_hang
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'))
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'));

CREATE POLICY "m1_write_dat_ban" ON public.dat_ban
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'))
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'));

-- Bật Supabase Realtime cho sơ đồ bàn & đặt bàn (kênh table-status-updates)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_publication WHERE pubname = 'supabase_realtime') THEN
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.ban;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.dat_ban;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
    END IF;
END
$$;
