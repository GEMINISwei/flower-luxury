import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.permissions import Permission
from shared.auth.identity import Identity, require
from shared.db.pagination import ItemList

from . import service
from .schema import VendorCreate, VendorInfo, VendorUpdate

router = APIRouter(prefix="/vendors", tags=["vendors"])

Reader = Annotated[Identity, Depends(require(Permission.VENDORS_READ))]
Writer = Annotated[Identity, Depends(require(Permission.VENDORS_WRITE))]


@router.get("")
async def list_vendors(_: Reader, include_inactive: bool = False) -> ItemList[VendorInfo]:
    """依名稱排序的完整清單。"""
    return await service.list_vendors(include_inactive=include_inactive)


@router.post("", status_code=201)
async def create_vendor(data: VendorCreate, _: Writer) -> VendorInfo:
    return await service.create_vendor(data)


@router.put("/{vendor_id}")
async def update_vendor(vendor_id: uuid.UUID, data: VendorUpdate, _: Writer) -> VendorInfo:
    return await service.update_vendor(vendor_id, data)


@router.delete("/{vendor_id}")
async def delete_vendor(vendor_id: uuid.UUID, _: Writer) -> VendorInfo:
    """沒有詢價過的會刪除, 詢價過的改為停用 (回傳的 `has_quotes` 是 true)。"""
    return await service.delete_vendor(vendor_id)
