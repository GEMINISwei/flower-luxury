"""brands 資料表的查詢。回傳 ORM 物件, 不做業務判斷。"""

import uuid
from collections.abc import Iterable

from sqlalchemy import ColumnElement, false, or_, select

from shared.db.session import db

from .model import Brand


def _in_use() -> ColumnElement[bool]:
    # 從外鍵找出所有引用者, 與刪除時資料庫擋下的條件一致: 品牌不必認得引用它的模組。
    brand_id = Brand.__table__.c.id
    return or_(
        false(),
        *(
            select(table).where(key.parent == brand_id).exists().correlate(Brand)
            for table in Brand.metadata.tables.values()
            for key in table.foreign_keys
            if key.column is brand_id and key.ondelete in (None, "RESTRICT", "NO ACTION")
        ),
    )


async def list_all(*, include_inactive: bool) -> list[tuple[Brand, bool]]:
    statement = select(Brand, _in_use()).order_by(Brand.name, Brand.id)
    if not include_inactive:
        statement = statement.where(Brand.is_active)
    return [(brand, in_use) for brand, in_use in await db().execute(statement)]


async def lock(brand_id: uuid.UUID) -> Brand | None:
    return await db().scalar(select(Brand).where(Brand.id == brand_id).with_for_update())


async def lock_shared(brand_id: uuid.UUID) -> Brand | None:
    """鎖到交易結束: 這段期間品牌不能被停用或刪除, 但不擋其他也要引用它的人。"""
    return await db().scalar(select(Brand).where(Brand.id == brand_id).with_for_update(read=True))


async def names(brand_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, str]:
    rows = await db().execute(select(Brand.id, Brand.name).where(Brand.id.in_(set(brand_ids))))
    return {brand_id: name for brand_id, name in rows}


async def is_in_use(brand_id: uuid.UUID) -> bool:
    return bool(await db().scalar(select(_in_use()).where(Brand.id == brand_id)))
