"""舊照片的轉換: 每張照片都要連回原本的商品, 檔案內容一個位元組都不能變。"""

from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text

from app.legacy_import import LegacyImportError, import_legacy
from app.legacy_photos import PhotoImport, import_legacy_photos
from app.registry import ENABLED_MODULES
from shared import uploads
from shared.db.session import db, engine
from shared.platform import event_bus, unit_of_work
from tests.app.test_legacy_import import BRAND, DELETED, LEGACY_TABLES, SOLD, STAFF

pytestmark = pytest.mark.integration

PHOTO_TABLE = (
    "CREATE TABLE legacy.product_photos (product_id uuid NOT NULL, storage_key varchar NOT NULL,"
    " original_storage_key varchar, original_filename varchar, original_media_type varchar,"
    " sort_order integer NOT NULL, uploaded_by varchar NOT NULL, id uuid PRIMARY KEY,"
    " created_at timestamp NOT NULL, updated_at timestamp)"
)
CURRENT = "a0000000-0000-4000-8000-000000000001"
EARLY = "a0000000-0000-4000-8000-000000000002"
NO_ORIGINAL = "a0000000-0000-4000-8000-000000000003"
OF_DELETED = "a0000000-0000-4000-8000-000000000004"

#: 舊版各個時期留下的檔案。內容是任意的位元組: 匯入只搬檔案, 不解碼。
FILES = {
    # 目前的格式: 原圖、大圖與三個預覽。
    "originals/aa.heic": b"aa original",
    "display/aa.full.webp": b"aa full",
    "display/aa.128.webp": b"aa 128",
    "display/aa.320.webp": b"aa 320",
    "display/aa.640.webp": b"aa 640",
    # 早期有原圖的: 大圖沒有 .full, 之後只補產過其中一個預覽。
    "originals/bb.jpg": b"bb original",
    "display/bb.webp": b"bb early display",
    "display/bb.128.webp": b"bb 128",
    # 最早期: 沒有保留原圖。
    "display/cc.webp": b"cc display",
    "originals/dd.png": b"dd original",
    "display/dd.full.webp": b"dd full",
}


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(uploads, "ROOT", tmp_path / "uploads")
    for name, content in FILES.items():
        path = tmp_path / "backup" / "products" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return tmp_path / "backup"


@pytest.fixture
async def legacy(db_ready: None) -> AsyncIterator[None]:
    async with engine().begin() as connection:
        await connection.execute(text("CREATE SCHEMA legacy"))
        for statement in (*LEGACY_TABLES, PHOTO_TABLE):
            await connection.execute(text(statement))
        await connection.execute(
            text("INSERT INTO legacy.brands VALUES ('Dior', true, :brand, '2026-10-20', NULL)"),
            {"brand": BRAND},
        )
        products = text(
            "INSERT INTO legacy.products (id, sku, name, brand_id, category, cost_price, status,"
            " main_photo_id, created_by, created_at, deleted_at) VALUES"
            " (:id, :sku, '手袋', :brand, '包包', 1, :status, :main, :staff,"
            " '2026-10-20', :deleted)"
        )
        common = {"brand": BRAND, "staff": STAFF}
        await connection.execute(
            products.bindparams(deleted=None),
            {**common, "id": SOLD, "sku": "A", "status": "sold", "main": EARLY},
        )
        await connection.execute(
            products,
            {
                **common,
                "id": DELETED,
                "sku": "B",
                "status": "not_acquired",
                "main": OF_DELETED,
                "deleted": datetime(2026, 10, 23),
            },
        )
        rows = [
            (CURRENT, SOLD, "aa.full", "originals/aa.heic", "手機 1.heic", "image/heic", 1),
            (EARLY, SOLD, "bb", "originals/bb.jpg", "front.jpg", "image/jpeg", 2),
            (NO_ORIGINAL, SOLD, "cc", None, None, None, 5),
            (OF_DELETED, DELETED, "dd.full", "originals/dd.png", "d.png", "image/png", 1),
        ]
        for photo, product, display, original, filename, media_type, order in rows:
            await connection.execute(
                text(
                    "INSERT INTO legacy.product_photos (id, product_id, storage_key,"
                    " original_storage_key, original_filename, original_media_type, sort_order,"
                    " uploaded_by, created_at) VALUES (:id, :product, :display, :original,"
                    " :filename, :media_type, :order, :staff, '2026-10-20 16:01:59.123456')"
                ),
                {
                    "id": photo,
                    "product": product,
                    "display": f"products/display/{display}.webp",
                    "original": original and f"products/{original}",
                    "filename": filename,
                    "media_type": media_type,
                    "order": order,
                    "staff": STAFF,
                },
            )
    yield
    async with engine().begin() as connection:
        await connection.execute(text("DROP SCHEMA legacy CASCADE"))


async def execute(sql: str, **params: str) -> None:
    async with engine().begin() as connection:
        await connection.execute(text(sql), params)


async def run_import(source: Path) -> PhotoImport:
    async with unit_of_work(event_bus(ENABLED_MODULES)):
        await db().execute(text("SET LOCAL TIME ZONE 'Asia/Taipei'"))
        await import_legacy()
        return await import_legacy_photos(source)


async def rows(sql: str) -> list[tuple[Any, ...]]:
    async with engine().connect() as connection:
        await connection.execute(text("SET LOCAL TIME ZONE 'UTC'"))
        return [tuple(row) for row in await connection.execute(text(sql))]


async def test_every_photo_keeps_its_product_order_and_main_photo(legacy, source):
    report = await run_import(source)

    assert report.photos == 4
    assert await rows(
        "SELECT f.id::text, p.id::text, f.sort_order, p.main_photo_id = f.id::text,"
        " f.original_filename, f.original_media_type, f.uploaded_by, f.created_at::text"
        " FROM product_photos f JOIN products p ON p.id = f.product_id ORDER BY f.id"
    ) == [
        (photo, product, order, main, name, media_type, STAFF, "2026-10-20 16:01:59.123456+00")
        for photo, product, order, main, name, media_type in [
            (CURRENT, SOLD, 1, False, "手機 1.heic", "image/heic"),
            (EARLY, SOLD, 2, True, "front.jpg", "image/jpeg"),
            (NO_ORIGINAL, SOLD, 5, False, None, None),
            (OF_DELETED, DELETED, 1, True, "d.png", "image/png"),
        ]
    ]


async def test_every_file_is_registered_under_its_old_path_with_the_same_content(legacy, source):
    report = await run_import(source)

    linked: dict[str, dict[str, str]] = {}
    for column, photo, path in await rows(
        "SELECT c.name, p.id::text, f.path FROM product_photos p"
        " CROSS JOIN LATERAL (VALUES ('original_id', original_id), ('display_id', display_id),"
        " ('preview_128_id', preview_128_id)) AS c (name, file_id)"
        " JOIN uploaded_files f ON f.id = c.file_id"
    ):
        linked.setdefault(column, {})[photo] = path
    assert linked == {
        "original_id": {
            CURRENT: "products/originals/aa.heic",
            EARLY: "products/originals/bb.jpg",
            OF_DELETED: "products/originals/dd.png",
        },
        # 有原圖卻沒有 .full 的, 舊版顯示的是從原圖產生的大圖; 留空, 第一次讀取時產生。
        "display_id": {
            CURRENT: "products/display/aa.full.webp",
            NO_ORIGINAL: "products/display/cc.webp",
            OF_DELETED: "products/display/dd.full.webp",
        },
        "preview_128_id": {
            CURRENT: "products/display/aa.128.webp",
            EARLY: "products/display/bb.128.webp",
        },
    }
    registered = await rows("SELECT path, size, content_type FROM uploaded_files")
    assert len(registered) == report.files == len(FILES) - 1
    for path, size, content_type in registered:
        content = (uploads.ROOT / path).read_bytes()
        assert content == FILES[path.removeprefix("products/")]
        assert size == len(content)
        assert content_type.startswith("image/")
    assert report.unused == ("products/display/bb.webp",)
    # 來源原封不動。
    assert (source / "products/originals/aa.heic").read_bytes() == b"aa original"


@pytest.mark.parametrize("missing", ["originals/aa.heic", "display/cc.webp"])
async def test_a_photo_without_its_file_cancels_the_whole_import(legacy, source, missing):
    (source / "products" / missing).unlink()

    with pytest.raises(LegacyImportError, match=missing):
        await run_import(source)

    assert await rows("SELECT count(*) FROM products") == [(0,)]
    assert await rows("SELECT count(*) FROM uploaded_files") == [(0,)]


async def test_a_different_file_already_in_place_cancels_the_import(legacy, source):
    target = uploads.ROOT / "products/originals/aa.heic"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"something else")

    with pytest.raises(LegacyImportError, match=r"aa\.heic"):
        await run_import(source)

    assert target.read_bytes() == b"something else"
    assert await rows("SELECT count(*) FROM products") == [(0,)]


async def test_an_interrupted_import_can_be_run_again(legacy, source):
    change_main = "UPDATE legacy.products SET main_photo_id = :photo WHERE id = CAST(:id AS uuid)"
    await execute(change_main, photo="gone", id=SOLD)
    with pytest.raises(LegacyImportError, match=SOLD):
        await run_import(source)
    await execute(change_main, photo=CURRENT, id=SOLD)

    assert (await run_import(source)).photos == 4


async def test_a_path_outside_the_products_directory_is_refused(legacy, source):
    await execute("UPDATE legacy.product_photos SET storage_key = 'products/../secret.webp'")

    with pytest.raises(LegacyImportError, match="secret"):
        await run_import(source)
