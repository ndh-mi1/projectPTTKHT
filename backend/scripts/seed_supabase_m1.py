"""Script idempotent nạp dữ liệu mẫu Module 1 & 5 tài khoản Supabase Auth lên Supabase Cloud."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.modules.m1_tables_auth.repository import SupabaseM1Repository


def main() -> None:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError("Thiếu SUPABASE_URL hoặc SUPABASE_SERVICE_ROLE_KEY trong backend/.env")

    repo = SupabaseM1Repository(settings.supabase_url, settings.supabase_service_role_key)
    result = repo.seed_if_empty()
    print("SUPABASE_SEED_RESULT:", result)


if __name__ == "__main__":
    main()
