"""商品照片的業務規則。

- 原圖原樣保留; 瀏覽用的圖片另外轉成 WebP, 每個檔案都登記在 `uploaded_files`。
- 商品的第一張照片自動成為主圖; 刪掉主圖時改用剩下的第一張。
- 已出售的商品只能看與下載。
- 刪除只刪紀錄, 檔案由平台每天的清理處理。
"""

import asyncio
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import UploadFile

from shared import uploads
from shared.auth.identity import Identity
from shared.db.base import utc_now
from shared.db.pagination import ItemList
from shared.db.session import db, release_connection
from shared.errors import found

from . import repository
from .errors import (
    PHOTO_BATCH_SIZE,
    PHOTO_NOT_FOUND,
    PHOTO_ORIGINAL_UNAVAILABLE,
    PRODUCT_NOT_FOUND,
)
from .images import PreparedPhoto, prepare_photo, render_photo
from .model import Product, ProductPhoto
from .schema import PhotoInfo, PhotoSize
from .service import lock_editable

MAX_BATCH_BYTES = 15 * 1024 * 1024

_COLUMNS: dict[PhotoSize, str] = {
    "full": "display_id",
    "128": "preview_128_id",
    "320": "preview_320_id",
    "640": "preview_640_id",
}
# 正式環境的 api 只有 512 MB: 舊照片第一次瀏覽時, 不能同時解碼整頁的高解析度原圖。
_RENDER_SLOTS = asyncio.Semaphore(2)


@dataclass(frozen=True)
class PhotoFile:
    path: Path
    media_type: str
    filename: str | None = None


async def _path(file_id: uuid.UUID | None) -> Path | None:
    path = await uploads.locate(file_id) if file_id else None
    if path is None or not await asyncio.to_thread(path.is_file):
        return None
    return path


async def _infos(product: Product) -> ItemList[PhotoInfo]:
    return ItemList(
        items=[
            PhotoInfo(
                id=photo.id,
                is_main=str(photo.id) == product.main_photo_id,
                sort_order=photo.sort_order,
                has_original=photo.original_id is not None,
            )
            for photo in await repository.photos_of(product.id)
        ]
    )


async def _read_batch(files: list[UploadFile]) -> list[bytes]:
    contents: list[bytes] = []
    remaining = MAX_BATCH_BYTES
    for file in files:
        # 多讀一個位元組就知道超過了, 不必把整個檔案讀進記憶體。
        content = await file.read(remaining + 1)
        remaining -= len(content)
        if not content or remaining < 0:
            raise PHOTO_BATCH_SIZE()
        contents.append(content)
    return contents


async def _save(content: bytes, media_type: str, suffix: str) -> uuid.UUID:
    stored = await uploads.save("products", content, content_type=media_type, suffix=suffix)
    return stored.id


async def _store(
    photo: PreparedPhoto, product: Product, sort_order: int, actor: Identity
) -> ProductPhoto:
    row = ProductPhoto(
        product_id=product.id,
        original_id=await _save(photo.original, photo.media_type, f".{photo.extension}"),
        original_filename=photo.filename,
        original_media_type=photo.media_type,
        sort_order=sort_order,
        uploaded_by=str(actor.id),
    )
    for size, content in photo.rendered.items():
        setattr(row, _COLUMNS[size], await _save(content, "image/webp", ".webp"))
    db().add(row)
    await db().flush()
    return row


def _touch(product: Product, actor: Identity) -> None:
    product.updated_by, product.updated_at = str(actor.id), utc_now()


async def list_photos(product_id: uuid.UUID) -> ItemList[PhotoInfo]:
    return await _infos(found(await repository.get(product_id), PRODUCT_NOT_FOUND))


async def upload_photos(
    product_id: uuid.UUID, files: list[UploadFile], *, actor: Identity
) -> ItemList[PhotoInfo]:
    # 轉檔很慢, 這段時間不佔著資料庫連線; 整批都有效才開始存檔。
    await release_connection()
    contents = await _read_batch(files)
    prepared = [
        await asyncio.to_thread(prepare_photo, content, file.filename)
        for content, file in zip(contents, files, strict=True)
    ]
    product = await lock_editable(product_id)
    last = max((row.sort_order for row in await repository.photos_of(product_id)), default=0)
    for sort_order, photo in enumerate(prepared, start=last + 1):
        row = await _store(photo, product, sort_order, actor)
        if product.main_photo_id is None:
            product.main_photo_id = str(row.id)
    _touch(product, actor)
    await db().flush()
    return await _infos(product)


async def set_main_photo(
    product_id: uuid.UUID, photo_id: uuid.UUID, *, actor: Identity
) -> ItemList[PhotoInfo]:
    product = await lock_editable(product_id)
    photo = found(await repository.photo_of(product_id, photo_id), PHOTO_NOT_FOUND)
    product.main_photo_id = str(photo.id)
    _touch(product, actor)
    await db().flush()
    return await _infos(product)


async def delete_photo(
    product_id: uuid.UUID, photo_id: uuid.UUID, *, actor: Identity
) -> ItemList[PhotoInfo]:
    product = await lock_editable(product_id)
    photo = found(await repository.photo_of(product_id, photo_id), PHOTO_NOT_FOUND)
    await db().delete(photo)
    await db().flush()
    if product.main_photo_id == str(photo_id):
        remaining = await repository.photos_of(product_id)
        product.main_photo_id = str(remaining[0].id) if remaining else None
    _touch(product, actor)
    await db().flush()
    return await _infos(product)


async def _render_missing(photo_id: uuid.UUID, size: PhotoSize) -> Path:
    """舊照片缺少的尺寸: 從原圖產生一次, 沒有原圖時用現有的大圖。"""
    await release_connection()
    async with _RENDER_SLOTS:
        # 鎖住這張照片: 同時讀取只產生一次, 產生的途中也不會被刪除。
        photo = found(await repository.readable_photo(photo_id, lock=True), PHOTO_NOT_FOUND)
        if path := await _path(getattr(photo, _COLUMNS[size])):
            return path
        source = await _path(photo.original_id) or await _path(photo.display_id)
        data = await asyncio.to_thread(found(source, PHOTO_NOT_FOUND).read_bytes)
        content = await asyncio.to_thread(render_photo, data, size)
        file_id = await _save(content, "image/webp", ".webp")
        setattr(photo, _COLUMNS[size], file_id)
        await db().flush()
        return found(await _path(file_id), PHOTO_NOT_FOUND)


async def read_photo(photo_id: uuid.UUID, size: PhotoSize) -> PhotoFile:
    photo = found(await repository.readable_photo(photo_id), PHOTO_NOT_FOUND)
    path = await _path(getattr(photo, _COLUMNS[size])) or await _render_missing(photo_id, size)
    return PhotoFile(path=path, media_type="image/webp")


async def read_original(photo_id: uuid.UUID) -> PhotoFile:
    photo = found(await repository.readable_photo(photo_id), PHOTO_NOT_FOUND)
    return PhotoFile(
        path=found(await _path(photo.original_id), PHOTO_ORIGINAL_UNAVAILABLE),
        media_type=found(photo.original_media_type, PHOTO_ORIGINAL_UNAVAILABLE),
        filename=found(photo.original_filename, PHOTO_ORIGINAL_UNAVAILABLE),
    )
