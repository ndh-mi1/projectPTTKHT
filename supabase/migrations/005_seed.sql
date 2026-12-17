-- ============================================================================
-- Migration 005: Dữ liệu mẫu Nhà hàng Bia hơi Hà Nội (Idempotent — Gói C)
-- Hiện tại bao gồm dữ liệu chuẩn M1 (Khu vực, Bàn) + M3 (Danh mục, Thực đơn).
-- Phần seed mẫu của M2 & M4 sẽ được bổ sung sau khi Gói B & Gói D merge.
-- ============================================================================

-- 1. Khu vực quán bia hơi (M1)
INSERT INTO public.khu_vuc (ten_khu_vuc, mo_ta, thu_tu) VALUES
    ('Sân vườn', 'Không gian ngoài trời thoáng mát, bàn dài tụ tập nhóm bạn', 1),
    ('Trong nhà', 'Khu vực có điều hòa, gần quầy rót bia', 2),
    ('Phòng VIP', 'Phòng riêng máy lạnh, phù hợp tiếp khách và đặt tiệc', 3)
ON CONFLICT (ten_khu_vuc) DO NOTHING;

-- 2. Sơ đồ 10 bàn mẫu theo 3 khu vực (M1)
INSERT INTO public.ban (so_ban, suc_chua, ma_khu_vuc, ghi_chu) VALUES
    ('SV-01', 4, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Sân vườn'), 'Gần cổng chính'),
    ('SV-02', 6, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Sân vườn'), 'Bàn nhóm 6 người'),
    ('SV-03', 6, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Sân vườn'), 'Có thể ghép với SV-02'),
    ('SV-04', 8, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Sân vườn'), 'Bàn dài cuối sân'),
    ('TN-01', 4, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Trong nhà'), 'Gần quầy bia'),
    ('TN-02', 4, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Trong nhà'), 'Bàn tiêu chuẩn'),
    ('TN-03', 6, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Trong nhà'), 'Gần màn chiếu bóng đá'),
    ('TN-04', 8, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Trong nhà'), 'Bàn dài trong nhà'),
    ('VIP-01', 10, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Phòng VIP'), 'Phòng VIP tầng 1'),
    ('VIP-02', 12, (SELECT ma_khu_vuc FROM public.khu_vuc WHERE ten_khu_vuc = 'Phòng VIP'), 'Phòng VIP lớn')
ON CONFLICT (so_ban) DO NOTHING;

-- 3. Danh mục thực đơn phân tách 2 trạm chế biến (M3)
INSERT INTO public.danh_muc_mon (ten_danh_muc, tram_che_bien, thu_tu) VALUES
    ('Bia hơi & Bia chai', 'QUAY_BIA', 1),
    ('Đồ uống khác', 'QUAY_BIA', 2),
    ('Đồ nhắm nhanh', 'BEP_NONG', 3),
    ('Món nướng / Xào / Lẩu', 'BEP_NONG', 4)
ON CONFLICT (ten_danh_muc) DO NOTHING;

-- 4. Thực đơn 15 món đặc trưng nhà hàng bia hơi Hà Nội (M3)
-- Quy ước: don_gia > 0; hầu hết món bếp để so_luong_con_lai = NULL (gạt tay),
-- 3 món đặc biệt giới hạn theo con/suất đầu ca có so_luong_con_lai cụ thể.
INSERT INTO public.mon_an (ma_mon_code, ten_mon, ma_danh_muc, don_vi_tinh, don_gia, con_mon, so_luong_con_lai, mo_ta) VALUES
    -- Trạm QUAY_BIA: Bia hơi & Bia chai
    ('M-BIA01', 'Bia hơi Hà Nội (cốc 330ml)', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Bia hơi & Bia chai'), 'Cốc', 12000, TRUE, NULL, 'Bia tươi rót lạnh tại quầy'),
    ('M-BIA02', 'Bia hơi Hà Nội (bình 1 lít)', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Bia hơi & Bia chai'), 'Bình', 35000, TRUE, NULL, 'Bình giữ lạnh cho bàn nhóm'),
    ('M-BIA03', 'Tháp bia tươi 3 lít', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Bia hơi & Bia chai'), 'Tháp', 105000, TRUE, NULL, 'Tháp bia kèm lõi đá trung tâm'),
    ('M-BIA04', 'Bia Trúc Bạch chai', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Bia hơi & Bia chai'), 'Chai', 28000, TRUE, NULL, 'Ướp lạnh sẵn tại quầy bar'),

    -- Trạm QUAY_BIA: Đồ uống khác
    ('M-DU01', 'Nước ngọt Coca-Cola / Pepsi', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ uống khác'), 'Lon', 15000, TRUE, NULL, 'Phục vụ kèm cốc đá'),
    ('M-DU02', 'Nước suối đóng chai 500ml', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ uống khác'), 'Chai', 10000, TRUE, NULL, 'Nước tinh khiết ướp mát'),
    ('M-DU03', 'Trà đá bình', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ uống khác'), 'Bình', 10000, TRUE, NULL, 'Bình trà đá phục vụ tại bàn'),

    -- Trạm BEP_NONG: Đồ nhắm nhanh
    ('M-NN01', 'Lạc luộc muối vừng', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ nhắm nhanh'), 'Đĩa', 25000, TRUE, NULL, 'Món nhắm khai vị ra nhanh'),
    ('M-NN02', 'Nem chua rán giòn', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ nhắm nhanh'), 'Đĩa', 55000, TRUE, NULL, '10 chiếc kèm tương ớt'),
    ('M-NN03', 'Đậu phụ rán tẩm hành', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ nhắm nhanh'), 'Đĩa', 45000, TRUE, NULL, 'Đậu Mơ rán giòn tẩm nước mắm hành'),
    ('M-NN04', 'Dưa chuột chẻ / Rau củ chấm muối vừng', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Đồ nhắm nhanh'), 'Đĩa', 30000, TRUE, NULL, 'Đồ nguội giải ngấy'),

    -- Trạm BEP_NONG: Món nướng / Xào / Lẩu (kèm 3 món đếm suất giới hạn)
    ('M-BC01', 'Bò xào cần tỏi', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Món nướng / Xào / Lẩu'), 'Đĩa', 145000, TRUE, NULL, 'Thịt bò xào lửa lớn'),
    ('M-BC02', 'Vịt nướng than hoa nguyên con', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Món nướng / Xào / Lẩu'), 'Con', 240000, TRUE, 8, 'Giới hạn số lượng theo mẻ nướng trong ca'),
    ('M-BC03', 'Mực khô nướng loại 1', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Món nướng / Xào / Lẩu'), 'Con', 190000, TRUE, 10, 'Mực câu Cửa Lò nướng cồn'),
    ('M-BC04', 'Cá chép om dưa (nồi lẩu)', (SELECT ma_danh_muc FROM public.danh_muc_mon WHERE ten_danh_muc = 'Món nướng / Xào / Lẩu'), 'Nồi', 280000, TRUE, 6, 'Giới hạn theo cá tươi nhập trong ngày')
ON CONFLICT (ma_mon_code) DO NOTHING;

-- ============================================================================
-- 5. Đảm bảo FK liên phân hệ M2 <-> M3 được gắn & Seed đơn phục vụ mẫu (Idempotent)
-- ============================================================================
DO $$
DECLARE
    v_ban_id   UUID;
    v_don_id   UUID := '88888888-8888-8888-8888-888888888901';
    v_ct1      UUID := '99999999-9999-9999-9999-999999999911';
    v_ct2      UUID := '99999999-9999-9999-9999-999999999912';
    v_ct3      UUID := '99999999-9999-9999-9999-999999999913';
    v_ct4      UUID := '99999999-9999-9999-9999-999999999914';
    v_m_bia1   UUID;
    v_m_bia2   UUID;
    v_m_lac    UUID;
    v_m_boxao  UUID;
BEGIN
    IF to_regprocedure('public.fn_m3_attach_m2_fks()') IS NOT NULL THEN
        PERFORM public.fn_m3_attach_m2_fks();
    END IF;
    IF to_regprocedure('public.fn_m2_attach_m3_fk()') IS NOT NULL THEN
        PERFORM public.fn_m2_attach_m3_fk();
    END IF;

    IF to_regclass('public.don_phuc_vu') IS NOT NULL
       AND NOT EXISTS (SELECT 1 FROM public.don_phuc_vu WHERE ma_don_code = 'DPV-SEED-001') THEN
        SELECT ma_ban INTO v_ban_id FROM public.ban WHERE so_ban = 'SV-01' LIMIT 1;

        IF v_ban_id IS NOT NULL
           AND NOT EXISTS (
               SELECT 1 FROM public.don_phuc_vu_ban WHERE ma_ban = v_ban_id AND dang_phuc_vu = TRUE
           ) THEN
            SELECT ma_mon INTO v_m_bia1  FROM public.mon_an WHERE ma_mon_code = 'M-BIA01' LIMIT 1;
            SELECT ma_mon INTO v_m_bia2  FROM public.mon_an WHERE ma_mon_code = 'M-BIA02' LIMIT 1;
            SELECT ma_mon INTO v_m_lac   FROM public.mon_an WHERE ma_mon_code = 'M-NN01'  LIMIT 1;
            SELECT ma_mon INTO v_m_boxao FROM public.mon_an WHERE ma_mon_code = 'M-BC01'  LIMIT 1;

            IF v_m_bia1 IS NOT NULL AND v_m_bia2 IS NOT NULL AND v_m_lac IS NOT NULL AND v_m_boxao IS NOT NULL THEN
                INSERT INTO public.don_phuc_vu (ma_don, ma_don_code, so_khach, dot_hien_tai, trang_thai, ghi_chu)
                VALUES (v_don_id, 'DPV-SEED-001', 4, 2, 'DANG_MO', 'Đơn mẫu 2 đợt tại SV-01');

                INSERT INTO public.don_phuc_vu_ban (ma_don, ma_ban, la_ban_chinh, dang_phuc_vu)
                VALUES (v_don_id, v_ban_id, TRUE, TRUE);

                UPDATE public.ban SET trang_thai = 'DANG_PHUC_VU', updated_at = NOW() WHERE ma_ban = v_ban_id;

                INSERT INTO public.chi_tiet_order (
                    ma_chi_tiet, ma_don, ma_mon, ten_mon_snapshot, don_vi_tinh_snapshot,
                    tram_che_bien, dot_goi, so_luong, don_gia_tai_thoi_diem_goi, ghi_chu, trang_thai
                ) VALUES
                    (v_ct1, v_don_id, v_m_bia1,  'Bia hơi Hà Nội (cốc 330ml)', 'Cốc',  'QUAY_BIA', 1, 4, 12000,  'Rót ít bọt', 'DA_RA_MON'),
                    (v_ct2, v_don_id, v_m_lac,   'Lạc luộc muối vừng',          'Đĩa',  'BEP_NONG', 1, 1, 25000,  NULL,         'DA_RA_MON'),
                    (v_ct3, v_don_id, v_m_boxao, 'Bò xào cần tỏi',              'Đĩa',  'BEP_NONG', 1, 1, 145000, 'Ít cay, không hành', 'DANG_LAM'),
                    (v_ct4, v_don_id, v_m_bia2,  'Bia hơi Hà Nội (bình 1 lít)', 'Bình', 'QUAY_BIA', 2, 2, 35000,  'Đợt 2',      'CHO_CHE_BIEN')
                ON CONFLICT (ma_chi_tiet) DO NOTHING;

                INSERT INTO public.phieu_che_bien (
                    ma_don, ma_chi_tiet, ma_mon, so_ban, dot_goi, so_luong, ghi_chu, tram_che_bien, trang_thai
                ) VALUES
                    (v_don_id, v_ct1, v_m_bia1,  'SV-01', 1, 4, 'Rót ít bọt',        'QUAY_BIA', 'DA_RA_MON'),
                    (v_don_id, v_ct2, v_m_lac,   'SV-01', 1, 1, NULL,                'BEP_NONG', 'DA_RA_MON'),
                    (v_don_id, v_ct3, v_m_boxao, 'SV-01', 1, 1, 'Ít cay, không hành', 'BEP_NONG', 'DANG_LAM'),
                    (v_don_id, v_ct4, v_m_bia2,  'SV-01', 2, 2, 'Đợt 2',             'QUAY_BIA', 'CHO_CHE_BIEN')
                ON CONFLICT (ma_chi_tiet) DO NOTHING;

                INSERT INTO public.lich_su_ban (loai_bien_dong, ma_don_nguon, ma_ban_nguon, chi_tiet)
                VALUES ('MO_BAN', v_don_id, v_ban_id, 'Seed mẫu đơn DPV-SEED-001 tại bàn SV-01');
            END IF;
        END IF;
    END IF;
END
$$;

-- Lưu ý M4 (ca_lam_viec, hoa_don): yêu cầu ma_nv thuộc auth.users hợp lệ (THU_NGAN),
-- nên dữ liệu ca & hóa đơn được tạo qua giao diện /cashier hoặc bộ mock M4 sau khi tạo tài khoản Auth.

