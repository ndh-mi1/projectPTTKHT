-- ============================================================================
-- Migration 002: Module 2 — Phục vụ bàn, Gọi món nhiều đợt & Biến động bàn (Gói B)
-- Single-Writer Tables: don_phuc_vu, don_phuc_vu_ban, chi_tiet_order, lich_su_ban
-- Tương thích tuyệt đối với 000_shared_enums.sql, 001_m1_tables_auth.sql,
-- 003_m3_menu_kds.sql (fn_m3_attach_m2_fks) và 004_m4_billing_reports.sql.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Bảng Đơn phục vụ (Mỗi lượt tiếp nhận khách tại 1 hoặc cụm bàn ghép)
-- Quy tắc nghiệp vụ:
--   - Trạng thái dùng enum đóng băng public.order_status:
--     'DANG_MO' | 'CHO_THANH_TOAN' | 'DA_THANH_TOAN' | 'DA_HUY'
--   - don_goc_id: trỏ tới đơn cha khi tách đơn thanh toán riêng tại chỗ (QT1)
--   - don_gop_vao_id: trỏ tới đơn đích khi đơn này đã bị gộp vào đơn khác (trang_thai = 'DA_HUY')
CREATE TABLE IF NOT EXISTS public.don_phuc_vu (
    ma_don          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_don_code     VARCHAR(30) NOT NULL UNIQUE,
    ma_nv           UUID REFERENCES public.nhan_vien(ma_nv) ON DELETE SET NULL,
    ma_dat_ban      UUID REFERENCES public.dat_ban(ma_dat_ban) ON DELETE SET NULL,
    so_khach        INT NOT NULL DEFAULT 1 CHECK (so_khach > 0),
    dot_hien_tai    INT NOT NULL DEFAULT 0 CHECK (dot_hien_tai >= 0),
    trang_thai      public.order_status NOT NULL DEFAULT 'DANG_MO',
    don_goc_id      UUID REFERENCES public.don_phuc_vu(ma_don) ON DELETE SET NULL,
    don_gop_vao_id  UUID REFERENCES public.don_phuc_vu(ma_don) ON DELETE SET NULL,
    ghi_chu         TEXT,
    thoi_gian_mo    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    thoi_gian_dong  TIMESTAMPTZ NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_don_phuc_vu_thoi_gian
        CHECK (thoi_gian_dong IS NULL OR thoi_gian_dong >= thoi_gian_mo),
    CONSTRAINT ck_don_phuc_vu_khong_tu_tham_chieu
        CHECK (don_goc_id IS DISTINCT FROM ma_don AND don_gop_vao_id IS DISTINCT FROM ma_don)
);

-- 2. Bảng Liên kết Đơn phục vụ — Bàn (Thực thể hóa liên kết M–N theo Quy tắc 6 Bài 4)
-- Hỗ trợ gộp nhiều bàn vào 1 đơn và chuyển/tách bàn có lưu vết thời gian.
CREATE TABLE IF NOT EXISTS public.don_phuc_vu_ban (
    ma_don_ban      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_don          UUID NOT NULL REFERENCES public.don_phuc_vu(ma_don) ON DELETE CASCADE,
    ma_ban          UUID NOT NULL REFERENCES public.ban(ma_ban) ON DELETE RESTRICT,
    la_ban_chinh    BOOLEAN NOT NULL DEFAULT FALSE,
    dang_phuc_vu    BOOLEAN NOT NULL DEFAULT TRUE,
    thoi_gian_gan   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    thoi_gian_roi   TIMESTAMPTZ NULL,
    CONSTRAINT ck_don_phuc_vu_ban_thoi_gian
        CHECK (thoi_gian_roi IS NULL OR thoi_gian_roi >= thoi_gian_gan)
);

-- RÀNG BUỘC CỨNG QT1 TẠI MỨC CSDL (Slide 10 & 15 Bài 6b):
-- Một bàn vật lý tại một thời điểm chỉ được thuộc tối đa 1 đơn phục vụ đang hoạt động.
CREATE UNIQUE INDEX IF NOT EXISTS uq_m2_qt1_ban_dang_mo
    ON public.don_phuc_vu_ban (ma_ban)
    WHERE dang_phuc_vu = TRUE;

CREATE UNIQUE INDEX IF NOT EXISTS uq_m2_don_ban_active
    ON public.don_phuc_vu_ban (ma_don, ma_ban)
    WHERE dang_phuc_vu = TRUE;

-- 3. Bảng Chi tiết Order theo đợt gọi món
-- Quy tắc nghiệp vụ:
--   - QT3: don_gia_tai_thoi_diem_goi cố định tại thời điểm gọi để tránh lệch bill khi đổi giá menu.
--   - Phi chuẩn hóa có chủ đích (Slide 13 Bài 6b): ten_mon_snapshot, don_vi_tinh_snapshot,
--     tram_che_bien và cột sinh tự động thanh_tien giúp tạm tính & hiển thị tức thời.
--   - Kiểm soát hủy món (2.3): khi trang_thai = 'DA_HUY' bắt buộc có ly_do_huy;
--     nếu hủy từ DANG_LAM hoặc DA_RA_MON bắt buộc có nguoi_duyet_huy (vai trò QUAN_LY).
CREATE TABLE IF NOT EXISTS public.chi_tiet_order (
    ma_chi_tiet                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ma_don                      UUID NOT NULL REFERENCES public.don_phuc_vu(ma_don) ON DELETE CASCADE,
    ma_mon                      UUID NOT NULL,
    ten_mon_snapshot            VARCHAR(120) NOT NULL CHECK (length(btrim(ten_mon_snapshot)) > 0),
    don_vi_tinh_snapshot        VARCHAR(30) NOT NULL DEFAULT 'Phần',
    tram_che_bien               public.station_type NOT NULL,
    dot_goi                     INT NOT NULL DEFAULT 1 CHECK (dot_goi >= 1),
    so_luong                    INT NOT NULL CHECK (so_luong > 0),
    don_gia_tai_thoi_diem_goi   NUMERIC(12,0) NOT NULL CHECK (don_gia_tai_thoi_diem_goi > 0),
    thanh_tien                  NUMERIC(12,0) GENERATED ALWAYS AS (so_luong * don_gia_tai_thoi_diem_goi) STORED,
    ghi_chu                     TEXT,
    trang_thai                  public.kds_status NOT NULL DEFAULT 'CHO_CHE_BIEN',
    nguoi_goi                   UUID REFERENCES public.nhan_vien(ma_nv) ON DELETE SET NULL,
    nguoi_duyet_huy             UUID REFERENCES public.nhan_vien(ma_nv) ON DELETE SET NULL,
    ly_do_huy                   TEXT NULL,
    thoi_gian_goi               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    thoi_gian_huy               TIMESTAMPTZ NULL,
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_chi_tiet_huy_co_ly_do
        CHECK (trang_thai <> 'DA_HUY' OR (ly_do_huy IS NOT NULL AND length(btrim(ly_do_huy)) > 0))
);

-- 4. Bảng Lịch sử Biến động Bàn (Truy vết 100% thao tác Mở/Chuyển/Gộp/Tách/Đóng đơn)
CREATE TABLE IF NOT EXISTS public.lich_su_ban (
    ma_lich_su      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    loai_bien_dong  VARCHAR(30) NOT NULL CHECK (
        loai_bien_dong IN (
            'MO_BAN',
            'CHUYEN_BAN',
            'GOP_BAN',
            'TACH_BAN',
            'TACH_DON',
            'YEU_CAU_THANH_TOAN',
            'DONG_DON'
        )
    ),
    ma_don_nguon    UUID NOT NULL REFERENCES public.don_phuc_vu(ma_don) ON DELETE CASCADE,
    ma_don_dich     UUID REFERENCES public.don_phuc_vu(ma_don) ON DELETE SET NULL,
    ma_ban_nguon    UUID REFERENCES public.ban(ma_ban) ON DELETE SET NULL,
    ma_ban_dich     UUID REFERENCES public.ban(ma_ban) ON DELETE SET NULL,
    nguoi_thuc_hien UUID REFERENCES public.nhan_vien(ma_nv) ON DELETE SET NULL,
    chi_tiet        TEXT,
    thoi_gian       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- Gắn khóa ngoại có điều kiện sang M3 (public.mon_an) và kích hoạt fn_m3_attach_m2_fks()
-- Cho phép chạy 002 trước hoặc sau 003 mà không gặp lỗi phụ thuộc thứ tự.
-- ============================================================================
CREATE OR REPLACE FUNCTION public.fn_m2_attach_m3_fk()
RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF to_regclass('public.mon_an') IS NOT NULL
       AND NOT EXISTS (
           SELECT 1 FROM pg_constraint WHERE conname = 'fk_chi_tiet_order_mon_an'
       ) THEN
        ALTER TABLE public.chi_tiet_order
            ADD CONSTRAINT fk_chi_tiet_order_mon_an
            FOREIGN KEY (ma_mon) REFERENCES public.mon_an(ma_mon) ON DELETE RESTRICT;
    END IF;

    IF to_regprocedure('public.fn_m3_attach_m2_fks()') IS NOT NULL THEN
        PERFORM public.fn_m3_attach_m2_fks();
    END IF;
END;
$$;

SELECT public.fn_m2_attach_m3_fk();

-- ============================================================================
-- Triggers & Ràng buộc toàn vẹn động (Slide 11 & 15 Bài 6b)
-- ============================================================================

-- T1: Tự động cập nhật updated_at cho don_phuc_vu & chi_tiet_order
CREATE OR REPLACE FUNCTION public.fn_m2_touch_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
SET search_path = public
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_m2_touch_don_phuc_vu ON public.don_phuc_vu;
CREATE TRIGGER trg_m2_touch_don_phuc_vu
    BEFORE UPDATE ON public.don_phuc_vu
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m2_touch_updated_at();

DROP TRIGGER IF EXISTS trg_m2_touch_chi_tiet_order ON public.chi_tiet_order;
CREATE TRIGGER trg_m2_touch_chi_tiet_order
    BEFORE UPDATE ON public.chi_tiet_order
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m2_touch_updated_at();

-- T2 (Ràng buộc động 2.3 — Kiểm soát hủy món đã chế biến / đã ra món):
-- Chặn hủy món đang làm hoặc đã ra bàn nếu thiếu Quản lý duyệt hợp lệ.
CREATE OR REPLACE FUNCTION public.fn_m2_guard_cancel_approval()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_role public.user_role;
BEGIN
    IF NEW.trang_thai = 'DA_HUY' AND OLD.trang_thai IS DISTINCT FROM 'DA_HUY' THEN
        IF NEW.thoi_gian_huy IS NULL THEN
            NEW.thoi_gian_huy := NOW();
        END IF;

        IF OLD.trang_thai IN ('DANG_LAM', 'DA_RA_MON') THEN
            IF NEW.nguoi_duyet_huy IS NULL THEN
                RAISE EXCEPTION 'Hủy món ở trạng thái % bắt buộc có Quản lý xác nhận duyệt (nguoi_duyet_huy).', OLD.trang_thai;
            END IF;

            SELECT vai_tro INTO v_role
            FROM public.nhan_vien
            WHERE ma_nv = NEW.nguoi_duyet_huy AND trang_thai = TRUE;

            IF v_role IS DISTINCT FROM 'QUAN_LY' THEN
                RAISE EXCEPTION 'Người duyệt hủy món phải là Quản lý đang hoạt động (QUAN_LY).';
            END IF;
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_m2_guard_cancel_approval ON public.chi_tiet_order;
CREATE TRIGGER trg_m2_guard_cancel_approval
    BEFORE UPDATE OF trang_thai ON public.chi_tiet_order
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m2_guard_cancel_approval();

-- T3 (Luật ứng xử khi đóng/hủy đơn): Tự động giải phóng liên kết don_phuc_vu_ban
-- để đảm bảo QT1 luôn mở khóa bàn vật lý ngay khi đơn đóng.
CREATE OR REPLACE FUNCTION public.fn_m2_release_tables_on_order_close()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF NEW.trang_thai IN ('DA_THANH_TOAN', 'DA_HUY')
       AND OLD.trang_thai NOT IN ('DA_THANH_TOAN', 'DA_HUY') THEN
        IF NEW.thoi_gian_dong IS NULL THEN
            NEW.thoi_gian_dong := NOW();
        END IF;

        UPDATE public.don_phuc_vu_ban
        SET dang_phuc_vu = FALSE,
            thoi_gian_roi = COALESCE(thoi_gian_roi, NOW())
        WHERE ma_don = NEW.ma_don
          AND dang_phuc_vu = TRUE;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_m2_release_tables_on_order_close ON public.don_phuc_vu;
CREATE TRIGGER trg_m2_release_tables_on_order_close
    BEFORE UPDATE OF trang_thai ON public.don_phuc_vu
    FOR EACH ROW
    EXECUTE FUNCTION public.fn_m2_release_tables_on_order_close();

-- ============================================================================
-- Chỉ mục (Indexes) theo nguyên tắc Slide 14 Bài 6b
-- "Tìm kiếm trên thuộc tính gì thì lập chỉ mục trên thuộc tính đó"
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_don_phuc_vu_trang_thai_mo
    ON public.don_phuc_vu (trang_thai, thoi_gian_mo DESC);

CREATE INDEX IF NOT EXISTS idx_don_phuc_vu_don_goc
    ON public.don_phuc_vu (don_goc_id)
    WHERE don_goc_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_don_phuc_vu_ban_ma_don
    ON public.don_phuc_vu_ban (ma_don, dang_phuc_vu);

CREATE INDEX IF NOT EXISTS idx_chi_tiet_order_don_dot
    ON public.chi_tiet_order (ma_don, dot_goi, trang_thai);

CREATE INDEX IF NOT EXISTS idx_chi_tiet_order_ma_mon
    ON public.chi_tiet_order (ma_mon, trang_thai);

CREATE INDEX IF NOT EXISTS idx_lich_su_ban_don_thoi_gian
    ON public.lich_su_ban (ma_don_nguon, thoi_gian DESC);

-- ============================================================================
-- Row Level Security (RLS) & Supabase Realtime
-- ============================================================================
ALTER TABLE public.don_phuc_vu ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.don_phuc_vu_ban ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chi_tiet_order ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lich_su_ban ENABLE ROW LEVEL SECURITY;

-- Quyền đọc: mọi nhân viên đang đăng nhập đều xem được đơn phục vụ & chi tiết
CREATE POLICY "m2_read_don_phuc_vu" ON public.don_phuc_vu
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m2_read_don_phuc_vu_ban" ON public.don_phuc_vu_ban
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m2_read_chi_tiet_order" ON public.chi_tiet_order
    FOR SELECT TO authenticated USING (TRUE);

CREATE POLICY "m2_read_lich_su_ban" ON public.lich_su_ban
    FOR SELECT TO authenticated USING (TRUE);

-- Quyền ghi: Phục vụ, Thu ngân, Quản lý thao tác đơn/bàn; Bếp/Quầy bia được cập nhật tiến độ món
CREATE POLICY "m2_write_don_phuc_vu" ON public.don_phuc_vu
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'))
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'));

CREATE POLICY "m2_write_don_phuc_vu_ban" ON public.don_phuc_vu_ban
    FOR ALL TO authenticated
    USING (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'))
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'));

CREATE POLICY "m2_insert_chi_tiet_order" ON public.chi_tiet_order
    FOR INSERT TO authenticated
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'QUAN_LY'));

CREATE POLICY "m2_update_chi_tiet_order" ON public.chi_tiet_order
    FOR UPDATE TO authenticated
    USING (public.fn_current_user_role() IN ('PHUC_VU', 'BEP_QUAY_BIA', 'THU_NGAN', 'QUAN_LY'))
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'BEP_QUAY_BIA', 'THU_NGAN', 'QUAN_LY'));

CREATE POLICY "m2_write_lich_su_ban" ON public.lich_su_ban
    FOR INSERT TO authenticated
    WITH CHECK (public.fn_current_user_role() IN ('PHUC_VU', 'THU_NGAN', 'QUAN_LY'));

-- Bật Supabase Realtime cho 4 bảng M2
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_publication WHERE pubname = 'supabase_realtime') THEN
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.don_phuc_vu;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.don_phuc_vu_ban;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.chi_tiet_order;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
        BEGIN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.lich_su_ban;
        EXCEPTION WHEN duplicate_object THEN NULL;
        END;
    END IF;
END
$$;
