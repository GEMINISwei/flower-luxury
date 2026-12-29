"""舊版資料的轉換: 舊資料表放在 `legacy` schema, 欄位照舊版最後一版的結構。"""

from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy import text

from app.legacy_import import LegacyImportError, import_legacy
from app.registry import ENABLED_MODULES
from shared.db.session import db, engine
from shared.platform import event_bus, unit_of_work

pytestmark = pytest.mark.integration

LEGACY_TABLES = (
    "CREATE TABLE legacy.brands (name varchar NOT NULL, is_active boolean NOT NULL,"
    " id uuid PRIMARY KEY, created_at timestamp NOT NULL, updated_at timestamp)",
    "CREATE TABLE legacy.vendors (name varchar NOT NULL, note varchar, is_active boolean NOT NULL,"
    " id uuid PRIMARY KEY, created_at timestamp NOT NULL, updated_at timestamp,"
    " has_quotes boolean NOT NULL)",
    "CREATE TABLE legacy.products (sku varchar NOT NULL, name varchar NOT NULL,"
    " brand_id uuid NOT NULL, category varchar NOT NULL, model_name varchar,"
    " serial_number varchar, color varchar, year integer, cost_price integer NOT NULL,"
    " internal_note varchar, status varchar NOT NULL, main_photo_id varchar,"
    " created_by varchar NOT NULL, updated_by varchar, deleted_at timestamp,"
    " id uuid PRIMARY KEY, created_at timestamp NOT NULL, updated_at timestamp)",
    "CREATE TABLE legacy.product_status_history (product_id uuid NOT NULL, from_status varchar,"
    " to_status varchar NOT NULL, action varchar NOT NULL, reason varchar,"
    " changed_by varchar NOT NULL, operator_name varchar NOT NULL, changed_at timestamp NOT NULL,"
    " id uuid PRIMARY KEY, created_at timestamp NOT NULL, updated_at timestamp)",
)
BRAND = "11111111-1111-4111-8111-111111111111"
RETIRED = "22222222-2222-4222-8222-222222222222"
VENDOR = "33333333-3333-4333-8333-333333333333"
SOLD = "44444444-4444-4444-8444-444444444444"
DELETED = "55555555-5555-4555-8555-555555555555"
PHOTO = "66666666-6666-4666-8666-666666666666"
STAFF = "77777777-7777-4777-8777-777777777777"


@pytest.fixture
async def legacy(db_ready: None) -> AsyncIterator[None]:
    async with engine().begin() as connection:
        await connection.execute(text("CREATE SCHEMA legacy"))
        for statement in LEGACY_TABLES:
            await connection.execute(text(statement))
        await connection.execute(
            text(
                "INSERT INTO legacy.brands (id, name, is_active, created_at, updated_at) VALUES"
                " (:brand, 'Dior', true, '2026-10-20 16:01:59.123456', '2026-11-01 00:00:00'),"
                " (:retired, '香奈兒', false, '2026-10-21 00:00:00', NULL)"
            ),
            {"brand": BRAND, "retired": RETIRED},
        )
        await connection.execute(
            text(
                "INSERT INTO legacy.vendors"
                " (id, name, note, is_active, has_quotes, created_at, updated_at) VALUES"
                " (:vendor, 'Buyer', '備註', true, true, '2026-10-22 00:00:00', NULL)"
            ),
            {"vendor": VENDOR},
        )
        await connection.execute(
            text(
                "INSERT INTO legacy.products (id, sku, name, brand_id, category, model_name,"
                " serial_number, color, year, cost_price, internal_note, status, main_photo_id,"
                " created_by, updated_by, created_at, updated_at, deleted_at) VALUES"
                " (:sold, 'LX20261021ABCDE', '手袋', :brand, '包包', 'Classic', 'S-1', '黑', 2024,"
                "  3000, '備註', 'sold', :photo, :staff, :staff, '2026-10-20 16:01:59',"
                "  '2026-10-22 00:00:00', NULL),"
                " (:deleted, 'LX20261021FGHIJ', '鞋', :retired, '鞋子', NULL, NULL, NULL, NULL,"
                "  0, NULL, 'not_acquired', NULL, :staff, :staff, '2026-10-21 00:00:00',"
                "  '2026-10-23 00:00:00', '2026-10-23 00:00:00')"
            ),
            {
                "sold": SOLD,
                "deleted": DELETED,
                "brand": BRAND,
                "retired": RETIRED,
                "photo": PHOTO,
                "staff": STAFF,
            },
        )
        await connection.execute(
            text(
                "INSERT INTO legacy.product_status_history (id, product_id, from_status,"
                " to_status, action, reason, changed_by, operator_name, changed_at, created_at)"
                " VALUES (gen_random_uuid(), :sold, NULL, 'not_acquired', 'create', NULL, :staff,"
                " 'mei', '2026-10-20 16:01:59', '2026-10-20 16:01:59'),"
                " (gen_random_uuid(), :sold, 'not_acquired', 'sold', 'sale', NULL, :staff,"
                " 'mei', '2026-10-22 00:00:00', '2026-10-22 00:00:00')"
            ),
            {"sold": SOLD, "staff": STAFF},
        )
    yield
    async with engine().begin() as connection:
        await connection.execute(text("DROP SCHEMA legacy CASCADE"))


async def run_import() -> dict[str, int]:
    async with unit_of_work(event_bus(ENABLED_MODULES)):
        await db().execute(text("SET LOCAL TIME ZONE 'Asia/Taipei'"))
        return await import_legacy()


async def rows(sql: str) -> list[tuple[Any, ...]]:
    async with engine().connect() as connection:
        await connection.execute(text("SET LOCAL TIME ZONE 'UTC'"))
        return [tuple(row) for row in await connection.execute(text(sql))]


async def test_brands_and_vendors_keep_their_ids_and_values(legacy):
    counts = await run_import()

    assert (counts["brands"], counts["vendors"]) == (2, 1)
    brands = await rows(
        "SELECT id::text, name, is_active, created_at::text, updated_at::text"
        " FROM brands ORDER BY id"
    )
    # 舊版的時間是不帶時區的 UTC: 時間點不變, 與執行匯入的時區無關。沒更新過的用建立時間。
    assert brands == [
        (BRAND, "Dior", True, "2026-10-20 16:01:59.123456+00", "2026-11-01 00:00:00+00"),
        (RETIRED, "香奈兒", False, "2026-10-21 00:00:00+00", "2026-10-21 00:00:00+00"),
    ]
    assert await rows("SELECT id::text, name, note, is_active, has_quotes FROM vendors") == [
        (VENDOR, "Buyer", "備註", True, True)
    ]


async def test_nothing_is_imported_when_the_result_differs_from_the_source(legacy):
    async with engine().begin() as connection:
        await connection.execute(
            text(
                "INSERT INTO vendors (id, name, is_active, has_quotes, created_at, updated_at)"
                " VALUES (gen_random_uuid(), 'Already here', true, false, now(), now())"
            )
        )

    with pytest.raises(LegacyImportError, match="vendors"):
        await run_import()

    assert await rows("SELECT count(*) FROM brands") == [(0,)]


async def test_a_legacy_column_nobody_handles_stops_the_import(legacy):
    async with engine().begin() as connection:
        await connection.execute(text("ALTER TABLE legacy.vendors ADD COLUMN country varchar"))

    with pytest.raises(LegacyImportError, match="country"):
        await run_import()

    assert await rows("SELECT count(*) FROM brands") == [(0,)]


async def test_products_keep_their_links_and_deleted_ones_are_not_lost(legacy):
    counts = await run_import()

    assert (counts["products"], counts["product_status_history"]) == (2, 2)
    products = await rows(
        "SELECT p.id::text, p.sku, b.name, p.status, p.main_photo_id, p.cost_price, p.created_by,"
        " p.created_at::text, p.deleted_at::text"
        " FROM products p JOIN brands b ON b.id = p.brand_id ORDER BY p.sku"
    )
    assert products == [
        (
            *(SOLD, "LX20261021ABCDE", "Dior", "sold", PHOTO, 3000, STAFF),
            *("2026-10-20 16:01:59+00", None),
        ),
        (
            *(DELETED, "LX20261021FGHIJ", "香奈兒", "not_acquired", None, 0, STAFF),
            *("2026-10-21 00:00:00+00", "2026-10-23 00:00:00+00"),
        ),
    ]
    assert await rows(
        "SELECT product_id::text, from_status, to_status, action, operator_name, changed_at::text"
        " FROM product_status_history ORDER BY changed_at"
    ) == [
        (SOLD, None, "not_acquired", "create", "mei", "2026-10-20 16:01:59+00"),
        (SOLD, "not_acquired", "sold", "sale", "mei", "2026-10-22 00:00:00+00"),
    ]
