import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.permissions import Permission
from shared.auth.identity import Identity, require
from shared.db.pagination import ItemList

from . import service
from .schema import BrandCreate, BrandInfo, BrandUpdate

router = APIRouter(prefix="/brands", tags=["brands"])

Reader = Annotated[Identity, Depends(require(Permission.BRANDS_READ))]
Writer = Annotated[Identity, Depends(require(Permission.BRANDS_WRITE))]


@router.get("")
async def list_brands(_: Reader, include_inactive: bool = False) -> ItemList[BrandInfo]:
    """依名稱排序的完整清單。"""
    return await service.list_brands(include_inactive=include_inactive)


@router.post("", status_code=201)
async def create_brand(data: BrandCreate, _: Writer) -> BrandInfo:
    return await service.create_brand(data)


@router.put("/{brand_id}")
async def update_brand(brand_id: uuid.UUID, data: BrandUpdate, _: Writer) -> BrandInfo:
    return await service.update_brand(brand_id, data)


@router.delete("/{brand_id}")
async def delete_brand(brand_id: uuid.UUID, _: Writer) -> BrandInfo:
    """沒被引用的會刪除, 被引用的改為停用 (回傳的 `in_use` 是 true)。"""
    return await service.delete_brand(brand_id)
