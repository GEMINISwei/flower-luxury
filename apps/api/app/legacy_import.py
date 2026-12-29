"""舊版 (flower-luxury-old) 資料的一次性匯入。正式切換完成後整個檔案與測試一起刪除。

舊資料庫的資料表先放進同一個資料庫的 `legacy` schema, 這裡逐表複製到新的結構, 再核對一次。
整批在呼叫端的交易裡: 有任何出入就丟 `LegacyImportError`, 一筆都不會留下。

- `id` 一律照舊, 資料之間的關聯才會原樣保留。
- 舊版的時間是不帶時區的 UTC, 這裡轉成帶時區, 時間點不變。
- 舊資料表多出沒列在這裡的欄位時停下來: 寧可不匯入, 也不能安靜地丟掉資料。
"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Select,
    column,
    except_all,
    func,
    insert,
    literal_column,
    select,
    table,
)

from shared.db.session import db

LEGACY_SCHEMA = "legacy"


class LegacyImportError(Exception):
    """舊資料與新的結構對不上。"""


@dataclass(frozen=True)
class TableCopy:
    name: str
    #: 原樣複製的欄位。
    columns: tuple[str, ...]
    #: 共同欄位以外的時間欄位, 一樣從不帶時區的 UTC 轉換。
    timestamps: tuple[str, ...] = ()


#: 順序就是匯入的順序: 被參照的資料表排在前面。
TABLES = (
    TableCopy("brands", ("name", "is_active")),
    TableCopy("vendors", ("name", "note", "is_active", "has_quotes")),
    TableCopy(
        "products",
        (
            "sku",
            "name",
            "brand_id",
            "category",
            "model_name",
            "serial_number",
            "color",
            "year",
            "cost_price",
            "internal_note",
            "status",
            "main_photo_id",
            "created_by",
            "updated_by",
        ),
        timestamps=("deleted_at",),
    ),
    TableCopy(
        "product_status_history",
        (
            "product_id",
            "from_status",
            "to_status",
            "action",
            "reason",
            "changed_by",
            "operator_name",
        ),
        timestamps=("changed_at",),
    ),
)

#: 每張資料表都有的欄位 → 從舊資料表取值的 SQL。沒更新過的資料舊版是 NULL, 用建立時間。
_COMMON = {
    "id": "id",
    "created_at": "created_at AT TIME ZONE 'UTC'",
    "updated_at": "COALESCE(updated_at, created_at) AT TIME ZONE 'UTC'",
}


async def check_columns(item: TableCopy) -> None:
    catalog = table(
        "columns",
        column("table_schema"),
        column("table_name"),
        column("column_name"),
        schema="information_schema",
    )
    actual = set(
        await db().scalars(
            select(catalog.c.column_name).where(
                catalog.c.table_schema == LEGACY_SCHEMA, catalog.c.table_name == item.name
            )
        )
    )
    handled = {*_COMMON, *item.columns, *item.timestamps}
    if actual != handled:
        raise LegacyImportError(
            f"舊資料表 {item.name} 的欄位與預期不同: "
            f"沒有處理 {sorted(actual - handled)}, 找不到 {sorted(handled - actual)}"
        )


async def _copy(item: TableCopy) -> int:
    await check_columns(item)
    values = {
        **_COMMON,
        **{name: name for name in item.columns},
        **{name: f"{name} AT TIME ZONE 'UTC'" for name in item.timestamps},
    }
    fields: list[ColumnElement[Any]] = [
        literal_column(sql).label(name) for name, sql in values.items()
    ]
    source: Select[*tuple[Any, ...]] = select(*fields).select_from(
        table(item.name, schema=LEGACY_SCHEMA)
    )
    target = table(item.name, *(column(name) for name in values), schema="public")
    await db().execute(insert(target).from_select(list(values), source))

    imported = select(*target.c)
    for difference in (except_all(source, imported), except_all(imported, source)):
        count = await db().scalar(select(func.count()).select_from(difference.subquery()))
        if count:
            raise LegacyImportError(f"{item.name} 匯入後與舊資料不同: {count} 筆")
    return await db().scalar(select(func.count()).select_from(target)) or 0


async def import_legacy() -> dict[str, int]:
    """匯入照片以外的資料表, 回傳每張資料表的筆數。只能匯入到還沒有業務資料的資料庫。

    照片要連檔案一起搬, 由 `legacy_photos.import_legacy_photos()` 在同一個交易裡接著做。
    """
    return {item.name: await _copy(item) for item in TABLES}
