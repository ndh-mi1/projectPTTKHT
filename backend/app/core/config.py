"""Cấu hình chung cho hệ thống Backend FastAPI."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Đọc cấu hình từ biến môi trường / file .env."""

    app_name: str = "Bia Hoi POS API - Nhom 11"
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Chế độ kết nối: "auto" (dùng Supabase nếu đã điền đủ env, ngược lại chạy local SQLite demo)
    auth_mode: str = "auto"
    local_db_path: str = "bia_hoi_m1_local.db"
    local_jwt_secret: str = "mi3120-nhom11-biahoi-local-dev-jwt-secret"
    jwt_expire_minutes: int = 480  # 1 ca làm việc 8 tiếng
    reservation_hold_minutes: int = 15  # Quy tắc giữ bàn đặt trước 15 phút

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    database_url: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_supabase_auth_enabled(self) -> bool:
        if self.auth_mode == "local":
            return False
        return bool(self.supabase_url and self.supabase_anon_key and self.supabase_jwt_secret)

    @property
    def is_postgres_enabled(self) -> bool:
        if self.auth_mode == "local":
            return False
        return bool(self.database_url)

    @property
    def effective_jwt_secret(self) -> str:
        return self.supabase_jwt_secret or self.local_jwt_secret


@lru_cache
def get_settings() -> Settings:
    return Settings()
