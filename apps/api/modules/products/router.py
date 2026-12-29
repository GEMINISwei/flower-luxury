import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, UploadFile
from fastapi.responses import FileResponse

from app.permissions import Permission
from shared.auth.identity import Identity, require
from shared.db.pagination import ItemList, Page, PageParams

from . import photos, service
from .schema import (
    FieldSuggestions,
    MainPhotoForm,
    PhotoInfo,
    PhotoSize,
    ProductFilters,
    ProductForm,
    ProductInfo,
    StatusHistoryInfo,
    SuggestionField,
)

router = APIRouter(prefix="/products", tags=["products"])

Reader = Annotated[Identity, Depends(require(Permission.PRODUCTS_READ))]
Writer = Annotated[Identity, Depends(require(Permission.PRODUCTS_WRITE))]

#: 照片要登入才能看: 不留在瀏覽器或中間的快取, 登出後就讀不到。
_PRIVATE = {"Cache-Control": "private, no-store", "Vary": "Cookie"}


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


@router.get("/photos/{photo_id}/file", response_class=FileResponse)
async def read_photo(photo_id: uuid.UUID, _: Reader, size: PhotoSize = "full") -> FileResponse:
    """瀏覽用的圖片 (WebP)。數字是正方形預覽的邊長, `full` 的長邊最多 2048 px。"""
    photo = await photos.read_photo(photo_id, size)
    return FileResponse(photo.path, media_type=photo.media_type, headers=_PRIVATE)


@router.get("/photos/{photo_id}/download", response_class=FileResponse)
async def download_photo(photo_id: uuid.UUID, _: Reader) -> FileResponse:
    """上傳時的原始檔案與檔名。"""
    photo = await photos.read_original(photo_id)
    return FileResponse(
        photo.path, media_type=photo.media_type, filename=photo.filename, headers=_PRIVATE
    )


@router.get("/{product_id}/photos")
async def list_photos(product_id: uuid.UUID, _: Reader) -> ItemList[PhotoInfo]:
    return await photos.list_photos(product_id)


@router.post("/{product_id}/photos", status_code=201)
async def upload_photos(
    product_id: uuid.UUID, files: list[UploadFile], actor: Writer
) -> ItemList[PhotoInfo]:
    """JPEG、PNG、WebP 或 HEIC, 一次合計最多 15 MiB。商品的第一張照片自動成為主圖。"""
    return await photos.upload_photos(product_id, files, actor=actor)


@router.put("/{product_id}/photos/main")
async def set_main_photo(
    product_id: uuid.UUID, data: MainPhotoForm, actor: Writer
) -> ItemList[PhotoInfo]:
    return await photos.set_main_photo(product_id, data.photo_id, actor=actor)


@router.delete("/{product_id}/photos/{photo_id}")
async def delete_photo(
    product_id: uuid.UUID, photo_id: uuid.UUID, actor: Writer
) -> ItemList[PhotoInfo]:
    """刪除主圖時改用剩下的第一張。"""
    return await photos.delete_photo(product_id, photo_id, actor=actor)
