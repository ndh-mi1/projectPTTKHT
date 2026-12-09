"""Xác thực JWT Supabase & phân quyền RBAC 4 vai trò."""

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


class CurrentUser(BaseModel):
    """Thông tin người dùng đã xác thực từ JWT."""

    user_id: str
    email: str | None = None
    vai_tro: UserRole
    ma_nv: str | None = None


_bearer_scheme = HTTPBearer(auto_error=False)


def decode_supabase_jwt(token: str, settings: Settings) -> CurrentUser:
    """Giải mã và xác thực JWT do Supabase Auth cấp."""
    if not settings.supabase_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SUPABASE_JWT_SECRET chưa được cấu hình",
        )
    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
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
