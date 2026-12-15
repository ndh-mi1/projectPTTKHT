"""Xác thực JWT Supabase & phân quyền RBAC 4 vai trò."""

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from app.core.config import Settings, get_settings


class UserRole(str, Enum):
    PHUC_VU = "PHUC_VU"
    BEP_QUAY_BIA = "BEP_QUAY_BIA"
    THU_NGAN = "THU_NGAN"
    QUAN_LY = "QUAN_LY"


ROLE_DEFAULT_REDIRECT: dict[UserRole, str] = {
    UserRole.PHUC_VU: "/tables",
    UserRole.THU_NGAN: "/tables",
    UserRole.QUAN_LY: "/tables",
    UserRole.BEP_QUAY_BIA: "/kds",
}


class CurrentUser(BaseModel):
    """Thông tin người dùng đã xác thực từ Bearer JWT."""

    user_id: str
    email: str | None = None
    vai_tro: UserRole
    ma_nv: str | None = None
    ten_dang_nhap: str | None = None
    ho_ten: str | None = None


_bearer_scheme = HTTPBearer(auto_error=False)


def create_access_token(
    *,
    auth_user_id: str,
    ma_nv: str,
    ten_dang_nhap: str,
    ho_ten: str,
    vai_tro: UserRole,
    email: str,
    settings: Settings,
) -> str:
    """Ký JWT HS256 tương thích cấu trúc claims chuẩn Supabase Auth."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": auth_user_id,
        "aud": "authenticated",
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
        "app_metadata": {
            "vai_tro": vai_tro.value,
            "ma_nv": ma_nv,
            "ten_dang_nhap": ten_dang_nhap,
            "ho_ten": ho_ten,
        },
    }
    return jwt.encode(payload, settings.effective_jwt_secret, algorithm="HS256")


def decode_supabase_jwt(token: str, settings: Settings) -> CurrentUser:
    """Giải mã và xác thực JWT do Supabase Auth (hoặc Local Auth) cấp."""
    secret = settings.effective_jwt_secret
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT secret chưa được cấu hình",
        )
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token không hợp lệ hoặc đã hết hạn",
        ) from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu định danh người dùng trong token",
        )

    app_meta = payload.get("app_metadata") or {}
    user_meta = payload.get("user_metadata") or {}
    raw_role = app_meta.get("vai_tro") or user_meta.get("vai_tro") or UserRole.PHUC_VU.value
    try:
        role = UserRole(raw_role)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vai trò người dùng không hợp lệ",
        ) from exc

    return CurrentUser(
        user_id=user_id,
        email=payload.get("email"),
        vai_tro=role,
        ma_nv=app_meta.get("ma_nv"),
        ten_dang_nhap=app_meta.get("ten_dang_nhap"),
        ho_ten=app_meta.get("ho_ten"),
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    """Dependency bắt buộc đăng nhập."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yêu cầu đăng nhập (thiếu Bearer token)",
        )
    return decode_supabase_jwt(credentials.credentials, settings)


def require_roles(*allowed_roles: UserRole):
    """Dependency kiểm tra phân quyền theo vai trò RBAC."""

    async def _checker(
        user: Annotated[CurrentUser, Depends(get_current_user)],
    ) -> CurrentUser:
        if user.vai_tro not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Vai trò {user.vai_tro.value} không có quyền thực hiện thao tác này",
            )
        return user

    return _checker
