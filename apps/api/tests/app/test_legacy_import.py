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
)
BRAND = "11111111-1111-4111-8111-111111111111"
RETIRED = "22222222-2222-4222-8222-222222222222"
VENDOR = "33333333-3333-4333-8333-333333333333"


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
