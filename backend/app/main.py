"""Điểm khởi chạy chính của FastAPI — Mount 4 Module M1..M4."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.modules.m1_tables_auth.router import router as m1_router
from app.modules.m2_orders_service.router import router as m2_router
from app.modules.m3_menu_kds.router import router as m3_router
from app.modules.m4_billing_reports.router import router as m4_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API Hệ thống Quản lý Phục vụ Bàn Nhà hàng Bia hơi — Nhóm 11 (MI3120)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
async def health_check() -> dict:
    return {"status": "ok", "service": settings.app_name}


app.include_router(m1_router, prefix="/api/v1")
app.include_router(m2_router, prefix="/api/v1")
app.include_router(m3_router, prefix="/api/v1")
app.include_router(m4_router, prefix="/api/v1")
