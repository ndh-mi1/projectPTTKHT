"""Router khung cho Module 2: Mở bàn, Gọi món & Chuyển/Gộp bàn (Gói B)."""

from fastapi import APIRouter

router = APIRouter(prefix="/orders", tags=["M2 - Phục vụ bàn & Gọi món"])


@router.get("/health")
async def m2_health() -> dict:
    return {"module": "m2_orders_service", "status": "scaffold_ready"}
