import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.permissions import Permission
from shared.auth.identity import Identity, require
from shared.db.pagination import ItemList, Page, PageParams

from . import service
from .schema import (
    FieldSuggestions,
    ProductFilters,
    ProductForm,
    ProductInfo,
    StatusHistoryInfo,
    SuggestionField,
)

router = APIRouter(prefix="/products", tags=["products"])

Reader = Annotated[Identity, Depends(require(Permission.PRODUCTS_READ))]
Writer = Annotated[Identity, Depends(require(Permission.PRODUCTS_WRITE))]


class ProductQuery(PageParams, ProductFilters):
    """列表的分頁與篩選。FastAPI 的一條路由只能有一個 `Query()` 模型, 所以合在一起。"""


@router.get("")
async def list_products(_: Reader, query: Annotated[ProductQuery, Query()]) -> Page[ProductInfo]:
    """依建檔時間由新到舊。"""
    return await service.list_products(query, query)


@router.post("", status_code=201)
async def create_product(data: ProductForm, actor: Writer) -> ProductInfo:
    return await service.create_product(data, actor=actor)


# 要在 `/{product_id}` 之前, 否則 "suggestions" 會先被當成 id。
@router.get("/suggestions")
async def suggest(
    _: Reader, field: SuggestionField, q: Annotated[str, Query(max_length=100)] = ""
) -> FieldSuggestions:
    """欄位在既有商品中用過、且包含關鍵字的值, 最多 10 筆。"""
    return await service.suggest(field, q)


@router.get("/{product_id}")
async def get_product(product_id: uuid.UUID, _: Reader) -> ProductInfo:
    return await service.get_product(product_id)


@router.put("/{product_id}")
async def update_product(product_id: uuid.UUID, data: ProductForm, actor: Writer) -> ProductInfo:
    """已出售的商品不能修改。"""
    return await service.update_product(product_id, data, actor=actor)


@router.delete("/{product_id}", status_code=204)
async def delete_product(product_id: uuid.UUID, actor: Writer) -> None:
    """已出售的商品不能刪除。"""
    await service.delete_product(product_id, actor=actor)


@router.get("/{product_id}/history")
async def get_history(product_id: uuid.UUID, _: Reader) -> ItemList[StatusHistoryInfo]:
    """狀態變動的紀錄, 由新到舊。"""
    return await service.get_history(product_id)
