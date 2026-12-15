-- ============================================================================
-- Migration 003: Module 3 — Thực đơn & Điều phối KDS Bếp nóng / Quầy bia (Gói C)
-- Single-Writer Tables: danh_muc_mon, mon_an, phieu_che_bien
-- Chạy độc lập ngay sau 000 + 001; tự động gắn FK sang M2 nếu bảng M2 đã tồn tại.
-- ============================================================================

-- 1. Bảng Danh mục món (mỗi danh mục gắn 1 trạm chế biến: QUAY_BIA | BEP_NONG)
CREATE TABLE IF NOT EXISTS public.danh_muc_mon (
    ma_danh_muc     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ten_danh_muc    VARCHAR(80) NOT NULL UNIQUE,
    tram_che_bien   public.station_type NOT NULL,
    thu_tu          INT NOT NULL DEFAULT 1 CHECK (thu_tu >= 1),
    trang_thai      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Bảng Món ăn / Đồ uống
-- Quy tắc nghiệp vụ đã chốt:
--   - don_gia > 0 (không cho phép món 0đ để tránh spam/lạm dụng order)
--   - so_luong_con_lai NULL = không theo dõi tồn (gạt tay qua con_mon); >= 0 = tự trừ tồn
CREATE TABLE IF NOT EXISTS public.mon_an (
    ma_mon              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_mon_code         VARCHAR(20) NOT NULL UNIQUE,
    ten_mon             VARCHAR(120) NOT NULL CHECK (length(btrim(ten_mon)) > 0),
    ma_danh_muc         UUID NOT NULL REFERENCES public.danh_muc_mon(ma_danh_muc) ON DELETE RESTRICT,
    don_vi_tinh         VARCHAR(30) NOT NULL CHECK (length(btrim(don_vi_tinh)) > 0),
    don_gia             NUMERIC(12,0) NOT NULL CHECK (don_gia > 0),
    con_mon             BOOLEAN NOT NULL DEFAULT TRUE,
    so_luong_con_lai    INT NULL CHECK (so_luong_con_lai >= 0),
    mo_ta               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Bảng Phiếu chế biến KDS (tách luồng QUAY_BIA và BEP_NONG theo từng đợt gọi)
-- Lưu ý thiết kế: so_ban và tram_che_bien được phi chuẩn hóa có chủ đích (Slide 13 Bài 6b)
-- để hiển thị KDS tức thời và giữ lịch sử trạm khi bàn chuyển/gộp hoặc món đổi danh mục.
-- ma_chi_tiet UNIQUE đảm bảo idempotency khi M2 gọi dispatch_order_items bị retry.
CREATE TABLE IF NOT EXISTS public.phieu_che_bien (
    ma_phieu            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_don              UUID NOT NULL,
    ma_chi_tiet         UUID NOT NULL UNIQUE,
    ma_mon              UUID NOT NULL REFERENCES public.mon_an(ma_mon) ON DELETE RESTRICT,
    so_ban              VARCHAR(20) NOT NULL CHECK (length(btrim(so_ban)) > 0),
    dot_goi             INT NOT NULL DEFAULT 1 CHECK (dot_goi >= 1),
    so_luong            INT NOT NULL CHECK (so_luong > 0),
    ghi_chu             TEXT,
    tram_che_bien       public.station_type NOT NULL,
    trang_thai          public.kds_status NOT NULL DEFAULT 'CHO_CHE_BIEN',
    nguoi_xu_ly         UUID REFERENCES public.nhan_vien(ma_nv) ON DELETE SET NULL,
    thoi_gian_tao       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    thoi_gian_cap_nhat  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- Gắn khóa ngoại có điều kiện sang bảng Module 2 (don_phuc_vu, chi_tiet_order)
-- Cho phép chạy 003 trước hoặc sau 002 mà không lỗi. Sau khi M2 merge 002,
-- chỉ cần chạy: SELECT public.fn_m3_attach_m2_fks();
-- ============================================================================
CREATE OR REPLACE FUNCTION public.fn_m3_attach_m2_fks()
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF to_regclass('public.don_phuc_vu') IS NOT NULL
       AND NOT EXISTS (
           SELECT 1 FROM pg_constraint WHERE conname = 'fk_phieu_che_bien_don'
       ) THEN
        ALTER TABLE public.phieu_che_bien
            ADD CONSTRAINT fk_phieu_che_bien_don
            FOREIGN KEY (ma_don) REFERENCES public.don_phuc_vu(ma_don) ON DELETE CASCADE;
    END IF;

    IF to_regclass('public.chi_tiet_order') IS NOT NULL
       AND NOT EXISTS (
           SELECT 1 FROM pg_constraint WHERE conname = 'fk_phieu_che_bien_chi_tiet'
       ) THEN
        ALTER TABLE public.phieu_che_bien
            ADD CONSTRAINT fk_phieu_che_bien_chi_tiet
            FOREIGN KEY (ma_chi_tiet) REFERENCES public.chi_tiet_order(ma_chi_tiet) ON DELETE CASCADE;
    END IF;
END;
$$;

SELECT public.fn_m3_attach_m2_fks();

-- ============================================================================
-- Triggers & Ràng buộc toàn vẹn động (Slide 15 Bài 6b)
-- ============================================================================

-- T1: Đồng bộ tồn kho tùy chọn: nếu so_luong_con_lai = 0 thì tự động khóa con_mon = FALSE
CREATE OR REPLACE FUNCTION public.fn_m3_sync_stock_availability()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
    IF NEW.so_luong_con_lai = 0 THEN
        NEW.con_mon := FALSE;
    END IF;
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_m3_sync_stock_availability ON public.mon_an;
CREATE TRIGGER trg_m3_sync_stock_availability
    BEFORE INSERT OR UPDATE ON public.mon_an
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m3_sync_stock_availability();

-- T2 (QT2): Khi Bếp/Quầy chuyển 1 phiếu sang HET_MON -> tự động khóa mon_an.con_mon = FALSE
-- Không tự hủy các phiếu CHO_CHE_BIEN khác đang chờ từ đợt gọi trước.
CREATE OR REPLACE FUNCTION public.fn_m3_mark_item_out_of_stock()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF NEW.trang_thai = 'HET_MON' AND OLD.trang_thai IS DISTINCT FROM 'HET_MON' THEN
        UPDATE public.mon_an
        SET con_mon = FALSE,
            updated_at = NOW()
        WHERE ma_mon = NEW.ma_mon;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_m3_mark_item_out_of_stock ON public.phieu_che_bien;
CREATE TRIGGER trg_m3_mark_item_out_of_stock
    AFTER UPDATE OF trang_thai ON public.phieu_che_bien
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m3_mark_item_out_of_stock();

-- T3: Tự động cập nhật thoi_gian_cap_nhat khi sửa phiếu chế biến
CREATE OR REPLACE FUNCTION public.fn_m3_touch_phieu_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
    NEW.thoi_gian_cap_nhat := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_m3_touch_phieu_updated_at ON public.phieu_che_bien;
CREATE TRIGGER trg_m3_touch_phieu_updated_at
    BEFORE UPDATE ON public.phieu_che_bien
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m3_touch_phieu_updated_at();

-- ============================================================================
-- Chỉ mục (Indexes) phục vụ truy vấn KDS & Thực đơn
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_mon_an_danh_muc_con_mon
    ON public.mon_an (ma_danh_muc, con_mon);

CREATE INDEX IF NOT EXISTS idx_phieu_kds_tram_trang_thai
    ON public.phieu_che_bien (tram_che_bien, trang_thai, thoi_gian_tao);

CREATE INDEX IF NOT EXISTS idx_phieu_kds_ma_don
    ON public.phieu_che_bien (ma_don);

CREATE INDEX IF NOT EXISTS idx_phieu_kds_ma_mon_cho
    ON public.phieu_che_bien (ma_mon, trang_thai);

-- ============================================================================
-- Row Level Security (RLS) & Supabase Realtime
-- ============================================================================
ALTER TABLE public.danh_muc_mon ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mon_an ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.phieu_che_bien ENABLE ROW LEVEL SECURITY;

-- Đọc dữ liệu: mọi nhân viên đã đăng nhập đều xem được thực đơn & hàng đợi KDS
CREATE POLICY "m3_read_danh_muc_mon" ON public.danh_muc_mon
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m3_read_mon_an" ON public.mon_an
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m3_read_phieu_che_bien" ON public.phieu_che_bien
    FOR SELECT TO authenticated USING (TRUE);

-- Danh mục món: chỉ Quản lý CRUD
CREATE POLICY "m3_manage_danh_muc_mon" ON public.danh_muc_mon
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() = 'QUAN_LY')
    WITH CHECK (public.fn_current_user_role() = 'QUAN_LY');

-- Món ăn: Quản lý toàn quyền; Bếp/Quầy bia được cập nhật tình trạng món (API khóa quyền sửa giá)
CREATE POLICY "m3_insert_mon_an" ON public.mon_an
    FOR INSERT TO authenticated
    WITH CHECK (public.fn_current_user_role() = 'QUAN_LY');

CREATE POLICY "m3_delete_mon_an" ON public.mon_an
    FOR DELETE TO authenticated
    USING (public.fn_current_user_role() = 'QUAN_LY');

CREATE POLICY "m3_update_mon_an" ON public.mon_an
    FOR UPDATE TO authenticated
    USING (public.fn_current_user_role() IN ('QUAN_LY', 'BEP_QUAY_BIA'))
    WITH CHECK (public.fn_current_user_role() IN ('QUAN_LY', 'BEP_QUAY_BIA'));

-- Phiếu chế biến: Phục vụ / Quản lý tạo phiếu khi gửi đợt; Bếp / Quầy bia / Quản lý / Phục vụ cập nhật theo luồng
CREATE POLICY "m3_insert_phieu_che_bien" ON public.phieu_che_bien
    FOR INSERT TO authenticated
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'QUAN_LY'));

CREATE POLICY "m3_update_phieu_che_bien" ON public.phieu_che_bien
    FOR UPDATE TO authenticated
    USING (public.fn_current_user_role() IN ('BEP_QUAY_BIA', 'QUAN_LY', 'PHUC_VU'))
    WITH CHECK (public.fn_current_user_role() IN ('BEP_QUAY_BIA', 'QUAN_LY', 'PHUC_VU'));

-- Bật Supabase Realtime cho mon_an (QT2 cập nhật hết món tức thời) & phieu_che_bien (KDS)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_publication WHERE pubname = 'supabase_realtime') THEN
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.mon_an;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.phieu_che_bien;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
    END IF;
END
$$;
