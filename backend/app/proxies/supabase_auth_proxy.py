"""
«subsystem proxy» SupabaseAuthProxy — đóng gói giao tiếp với Supabase Auth (Module 1).
Hỗ trợ chế độ Supabase Cloud thật (khi đã điền .env) và chế độ Local PBKDF2+JWT để
chạy kiểm thử/demo độc lập không phụ thuộc mạng ngoài.
"""

import hashlib
import os
import uuid
from typing import Callable

from app.core.config import Settings, get_settings
from app.core.security import UserRole, create_access_token


def hash_password_pbkdf2(password: str, salt_hex: str | None = None) -> str:
    """Băm mật khẩu một chiều PBKDF2-HMAC-SHA256 kèm salt ngẫu nhiên 16 byte."""
    salt_bytes = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 100_000)
    return f"{salt_bytes.hex()}${digest.hex()}"


def verify_password_pbkdf2(password: str, stored_hash: str) -> bool:
    """Đối chiếu mật khẩu người dùng nhập với chuỗi băm đã lưu."""
    if "$" not in stored_hash:
        return False
    salt_hex, _ = stored_hash.split("$", 1)
    return hash_password_pbkdf2(password, salt_hex) == stored_hash


class AuthProxyError(Exception):
    """Ngoại lệ chung từ tầng proxy xác thực."""


class InvalidCredentialsError(AuthProxyError):
    """Sai email/tên đăng nhập hoặc mật khẩu."""


class SupabaseAuthProxy:
    """«subsystem proxy» giao tiếp với Supabase Auth."""

    def __init__(
        self,
        settings: Settings | None = None,
        local_hash_getter: Callable[[str], str | None] | None = None,
        local_hash_setter: Callable[[str, str, str], None] | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._local_hash_getter = local_hash_getter
        self._local_hash_setter = local_hash_setter

    def _supabase_client(self, use_service_role: bool = False):
        from supabase import create_client

        key = (
            self._settings.supabase_service_role_key
            if use_service_role
            else self._settings.supabase_anon_key
        )
        if not self._settings.supabase_url or not key:
            raise AuthProxyError("SUPABASE_URL hoặc SUPABASE_KEY chưa được cấu hình")
        return create_client(self._settings.supabase_url, key)

    def sign_in_with_password(
        self,
        *,
        email: str,
        password: str,
        auth_user_id: str,
        ma_nv: str,
        ten_dang_nhap: str,
        ho_ten: str,
        vai_tro: UserRole,
    ) -> dict:
        if self._settings.is_supabase_auth_enabled:
            client = self._supabase_client(use_service_role=False)
            try:
                res = client.auth.sign_in_with_password({"email": email, "password": password})
            except Exception as exc:
                raise InvalidCredentialsError("Tên đăng nhập hoặc mật khẩu không đúng") from exc
            if not res.session or not res.user:
                raise InvalidCredentialsError("Không tạo được phiên đăng nhập Supabase")
            return {
                "access_token": res.session.access_token,
                "refresh_token": res.session.refresh_token,
                "user_id": res.user.id,
                "email": res.user.email,
            }

        # Chế độ local demo/test (đối chiếu PBKDF2 và cấp JWT chuẩn Supabase claims)
        stored_hash = self._local_hash_getter(auth_user_id) if self._local_hash_getter else None
        if not stored_hash or not verify_password_pbkdf2(password, stored_hash):
            raise InvalidCredentialsError("Tên đăng nhập hoặc mật khẩu không đúng")

        token = create_access_token(
            auth_user_id=auth_user_id,
            ma_nv=ma_nv,
            ten_dang_nhap=ten_dang_nhap,
            ho_ten=ho_ten,
            vai_tro=vai_tro,
            email=email,
            settings=self._settings,
        )
        return {
            "access_token": token,
            "refresh_token": None,
            "user_id": auth_user_id,
            "email": email,
        }

    def create_auth_user(
        self,
        *,
        email: str,
        password: str,
        vai_tro: UserRole,
        ten_dang_nhap: str,
        ho_ten: str,
    ) -> str:
        """Tạo tài khoản mới trong auth.users (hoặc bảng local auth_users)."""
        if self._settings.is_supabase_auth_enabled and self._settings.supabase_service_role_key:
            client = self._supabase_client(use_service_role=True)
            res = client.auth.admin.create_user(
                {
                    "email": email,
                    "password": password,
                    "email_confirm": True,
                    "app_metadata": {
                        "vai_tro": vai_tro.value,
                        "ten_dang_nhap": ten_dang_nhap,
                        "ho_ten": ho_ten,
                    },
                }
            )
            if not res.user:
                raise AuthProxyError("Không thể tạo người dùng trên Supabase Auth")
            return str(res.user.id)

        new_auth_id = str(uuid.uuid4())
        if self._local_hash_setter:
            self._local_hash_setter(new_auth_id, email, hash_password_pbkdf2(password))
        return new_auth_id
