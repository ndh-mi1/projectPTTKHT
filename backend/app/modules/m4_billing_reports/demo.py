"""Chạy: python -m app.modules.m4_billing_reports.demo [--port 8000].

Cấp JWT cục bộ ký bằng khóa ngẫu nhiên mỗi lần chạy. Bộ xác thực JWT chung
vẫn kiểm chữ ký, audience, thời hạn và vai trò. Không ghi khóa vào file.
Token chỉ cấp qua terminal của người khởi chạy, không có API cấp token công khai.
"""

import argparse
from datetime import timedelta
import os
import secrets

from jose import jwt
import uvicorn

from .mock_data import DEMO_CASHIER_ID
from .models import now_vn


def main():
    parser = argparse.ArgumentParser(description="Demo M4 cục bộ, Mock Data, không giao dịch thật")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--frontend-origin", default="http://localhost:3000")
    args = parser.parse_args()
    secret = secrets.token_urlsafe(48)
    os.environ["SUPABASE_JWT_SECRET"] = secret
    os.environ["M4_DATA_SOURCE"] = "mock"
    os.environ["APP_ENV"] = "development"
    os.environ["CORS_ORIGINS"] = args.frontend_origin
    from app.core.config import get_settings
    get_settings.cache_clear()
    now = now_vn()
    token = jwt.encode({
        "sub": str(DEMO_CASHIER_ID), "aud": "authenticated",
        "iat": int(now.timestamp()), "exp": int((now + timedelta(hours=8)).timestamp()),
        "email": "cashier.m4@demo.local",
        "app_metadata": {"vai_tro": "THU_NGAN", "ma_nv": str(DEMO_CASHIER_ID)},
    }, secret, algorithm="HS256")
    print("\nM4 LOCAL MOCK — JWT expires in 8 hours. Paste into M4 > Ket noi demo.\n")
    print(token, flush=True)
    print(f"\nAPI: http://localhost:{args.port}/docs | Frontend: {args.frontend_origin}/cashier\n", flush=True)
    uvicorn.run("app.main:app", host="127.0.0.1", port=args.port, workers=1)


if __name__ == "__main__":
    main()
