"""Proxy đóng gói giao tiếp với Supabase Auth (dùng trong Module 1)."""

from supabase import Client, create_client
from app.core.config import Settings, get_settings


class SupabaseAuthProxy:
    """«subsystem proxy» giao tiếp với Supabase Auth."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _client(self, use_service_role: bool = False) -> Client:
        key = (
            self._settings.supabase_service_role_key
            if use_service_role
            else self._settings.supabase_anon_key
        )
        if not self._settings.supabase_url or not key:
            raise RuntimeError("SUPABASE_URL hoặc SUPABASE_KEY chưa được cấu hình")
        return create_client(self._settings.supabase_url, key)

    def sign_in_with_password(self, email: str, password: str) -> dict:
        client = self._client(use_service_role=False)
        res = client.auth.sign_in_with_password({"email": email, "password": password})
        return {
            "access_token": res.session.access_token if res.session else None,
            "refresh_token": res.session.refresh_token if res.session else None,
            "user_id": res.user.id if res.user else None,
            "email": res.user.email if res.user else None,
        }
