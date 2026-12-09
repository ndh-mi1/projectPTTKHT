-- ============================================================================
-- Migration 000: Shared ENUM Types (Frozen Contract — Role A)
-- Học phần MI3120 — Nhóm 11: Quản lý phục vụ bàn tại nhà hàng bia hơi
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_role') THEN
        CREATE TYPE user_role AS ENUM (
            'PHUC_VU',
            'BEP_QUAY_BIA',
            'THU_NGAN',
            'QUAN_LY'
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'table_status') THEN
        CREATE TYPE table_status AS ENUM (
            'TRONG',
            'DANG_PHUC_VU',
            'DA_DAT',
            'CHO_THANH_TOAN'
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'reservation_status') THEN
        CREATE TYPE reservation_status AS ENUM (
            'CHO_DEN',
            'DA_NHAN_BAN',
            'DA_HUY',
            'QUA_GIO'
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'station_type') THEN
        CREATE TYPE station_type AS ENUM (
            'QUAY_BIA',
            'BEP_NONG'
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'order_status') THEN
        CREATE TYPE order_status AS ENUM (
            'DANG_MO',
            'CHO_THANH_TOAN',
            'DA_THANH_TOAN',
            'DA_HUY'
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'kds_status') THEN
        CREATE TYPE kds_status AS ENUM (
            'CHO_CHE_BIEN',
            'DANG_LAM',
            'DA_RA_MON',
            'DA_HUY',
            'HET_MON'
        );
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'payment_method') THEN
        CREATE TYPE payment_method AS ENUM (
            'TIEN_MAT',
            'CHUYEN_KHOAN_QR'
        );
    END IF;
END
$$;
