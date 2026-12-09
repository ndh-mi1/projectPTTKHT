"""Router khung cho Module 4: Thu ngân, Hóa đơn & Báo cáo (Gói D)."""

from fastapi import APIRouter

router = APIRouter(tags=["M4 - Thu ngân & Báo cáo doanh thu"])


@router.get("/billing/health")
async def m4_billing_health() -> dict:
    return {"module": "m4_billing", "status": "scaffold_ready"}


@router.get("/reports/health")
async def m4_reports_health() -> dict:
    return {"module": "m4_reports", "status": "scaffold_ready"}
