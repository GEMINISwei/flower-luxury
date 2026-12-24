"""vendors 資料表的查詢。回傳 ORM 物件, 不做業務判斷。"""

import uuid

from sqlalchemy import select

from shared.db.session import db

from .model import Vendor


async def list_all(*, include_inactive: bool) -> list[Vendor]:
    statement = select(Vendor).order_by(Vendor.name, Vendor.id)
    if not include_inactive:
        statement = statement.where(Vendor.is_active)
    return list((await db().scalars(statement)).all())


async def lock(vendor_id: uuid.UUID) -> Vendor | None:
    return await db().scalar(select(Vendor).where(Vendor.id == vendor_id).with_for_update())
