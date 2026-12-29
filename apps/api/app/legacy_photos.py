"""舊版商品照片的匯入: 接在 `legacy_import.import_legacy()` 之後, 用同一個交易。

舊資料表存檔案的路徑, 這裡改成登記在 `uploaded_files` 再用外鍵指過去, 路徑不變。檔案從舊版備份
解開的目錄複製過來, 逐一比對雜湊值; 來源只讀, 不會被改動。

- 有任何一張照片找不到檔案、內容不同或商品的主圖對不上就丟 `LegacyImportError`, 一筆都不會留下。
- 缺少的預覽不算遺失: 舊版也是讀取時才從原圖產生, 匯入後照樣在第一次讀取時補上。
"""

import asyncio
import hashlib
import os
import shutil
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC
from pathlib import Path, PurePosixPath
from typing import Any

from sqlalchemy import Uuid, column, insert, table, text

from app.legacy_import import LegacyImportError, TableCopy, check_columns
from shared import uploads
from shared.db.session import db

_LEGACY = TableCopy(
    "product_photos",
    (
        "product_id",
        "storage_key",
        "original_storage_key",
        "original_filename",
        "original_media_type",
        "sort_order",
        "uploaded_by",
    ),
)
_FILE_COLUMNS = ("original_id", "display_id", "preview_128_id", "preview_320_id", "preview_640_id")
_COPIED = ("original_filename", "original_media_type", "sort_order", "uploaded_by")
_PHOTOS = table(
    "product_photos",
    *(column(name, Uuid()) for name in ("id", "product_id", *_FILE_COLUMNS)),
    *(column(name) for name in (*_COPIED, "created_at", "updated_at")),
    schema="public",
)

# 匯入後的每一列換回舊版的寫法 (路徑而不是檔案 id) 再比, 兩邊要完全相同。
_DIFFERENCES = text("""
    WITH before AS (
        SELECT id, product_id, original_storage_key, original_filename, original_media_type,
               sort_order, uploaded_by, created_at AT TIME ZONE 'UTC' AS created_at
          FROM legacy.product_photos
    ), after AS (
        SELECT p.id, p.product_id, f.path, p.original_filename, p.original_media_type,
               p.sort_order, p.uploaded_by, p.created_at
          FROM public.product_photos p LEFT JOIN uploaded_files f ON f.id = p.original_id
    )
    SELECT (SELECT count(*) FROM (SELECT * FROM before EXCEPT ALL SELECT * FROM after) a)
         + (SELECT count(*) FROM (SELECT * FROM after EXCEPT ALL SELECT * FROM before) b)
""")
_BROKEN_MAIN = text("""
    SELECT p.id::text FROM products p
     WHERE p.main_photo_id IS NOT NULL
       AND NOT EXISTS (SELECT 1 FROM product_photos f
                        WHERE f.id::text = p.main_photo_id AND f.product_id = p.id)
     ORDER BY p.id
""")


@dataclass(frozen=True)
class PhotoImport:
    photos: int
    files: int
    #: 來源裡沒有任何照片用到的檔案 (舊版刪除失敗留下的, 或已被較新的大圖取代)。不會匯入。
    unused: tuple[str, ...]


def _find(source: Path, key: str) -> bool:
    parts = PurePosixPath(key).parts
    if len(parts) < 2 or parts[0] != "products" or ".." in parts:
        raise LegacyImportError(f"照片的路徑不在 products/ 底下: {key}")
    return (source / key).is_file()


def _files_of(source: Path, photo: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    """這張照片的每個檔案 (欄位 → 路徑), 以及應該存在卻找不到的。"""
    original, stored = photo["original_storage_key"], PurePosixPath(photo["storage_key"])
    base = stored.stem.removesuffix(".full")
    # 有原圖時舊版顯示的一定是 .full 的大圖 (沒有就從原圖產生); 沒有原圖時只有資料表記的那一張。
    display = str(stored.with_name(f"{base}.full.webp")) if original else str(stored)
    required = original or display
    candidates = {
        "original_id": original,
        "display_id": display,
        **{f"preview_{size}_id": f"{stored.parent}/{base}.{size}.webp" for size in (128, 320, 640)},
    }
    files = {name: key for name, key in candidates.items() if key and _find(source, key)}
    return files, [] if required in files.values() else [required]


def _digest(path: Path) -> str:
    with path.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest()


def _copy(source: Path, target: Path) -> int:
    expected = _digest(source)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = uploads.ROOT / uploads.TEMP_DIR / target.name
        temporary.parent.mkdir(exist_ok=True)
        try:
            shutil.copyfile(source, temporary)
            with temporary.open("rb") as written:
                os.fsync(written.fileno())
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    # 已經在那裡的檔案也比: 可能是上一次匯入到一半留下的。
    if _digest(target) != expected:
        raise LegacyImportError(f"照片複製後內容不同: {target.relative_to(uploads.ROOT)}")
    return target.stat().st_size


async def _register(source: Path, key: str, content_type: str) -> uuid.UUID:
    size = await asyncio.to_thread(_copy, source / key, uploads.ROOT / key)
    record = uploads.UploadedFile(
        id=uuid.uuid7(), module="products", path=key, size=size, content_type=content_type
    )
    db().add(record)
    return record.id


def _unused(source: Path, used: Iterable[str]) -> tuple[str, ...]:
    present = {
        str(path.relative_to(source)) for path in (source / "products").rglob("*") if path.is_file()
    }
    return tuple(sorted(present - set(used)))


async def import_legacy_photos(source: Path) -> PhotoImport:
    """`source` 是舊版上傳目錄的備份解開的位置, 底下有 `products/`。"""
    await check_columns(_LEGACY)
    rows = await db().execute(text("SELECT * FROM legacy.product_photos ORDER BY created_at, id"))
    photos = [dict(row) for row in rows.mappings()]
    found = [await asyncio.to_thread(_files_of, source, photo) for photo in photos]
    if missing := [key for _, keys in found for key in keys]:
        raise LegacyImportError(f"有 {len(missing)} 張照片找不到檔案: {', '.join(missing)}")

    for photo, (files, _) in zip(photos, found, strict=True):
        ids = {
            name: await _register(
                source,
                key,
                photo["original_media_type"] if name == "original_id" else "image/webp",
            )
            for name, key in files.items()
        }
        await db().flush()
        await db().execute(
            insert(_PHOTOS).values(
                id=photo["id"],
                product_id=photo["product_id"],
                created_at=photo["created_at"].replace(tzinfo=UTC),
                updated_at=(photo["updated_at"] or photo["created_at"]).replace(tzinfo=UTC),
                **{name: photo[name] for name in _COPIED},
                **{name: ids.get(name) for name in _FILE_COLUMNS},
            )
        )

    if count := await db().scalar(_DIFFERENCES):
        raise LegacyImportError(f"product_photos 匯入後與舊資料不同: {count} 筆")
    if broken := (await db().scalars(_BROKEN_MAIN)).all():
        raise LegacyImportError(f"商品的主圖不在它的照片裡: {', '.join(broken)}")
    used = [key for files, _ in found for key in files.values()]
    return PhotoImport(len(photos), len(used), await asyncio.to_thread(_unused, source, used))
