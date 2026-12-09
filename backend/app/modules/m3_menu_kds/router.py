"""Router khung cho Module 3: Thực đơn & Điều phối Bếp/Quầy bia (Gói C)."""

from fastapi import APIRouter

router = APIRouter(tags=["M3 - Thực đơn & KDS Bếp/Quầy bia"])


@router.get("/menu/health")
async def m3_menu_health() -> dict:
    return {"module": "m3_menu", "status": "scaffold_ready"}


@router.get("/kds/health")
async def m3_kds_health() -> dict:
    return {"module": "m3_kds", "status": "scaffold_ready"}
