"""products 相關資料表的查詢。回傳 ORM 物件, 不做業務判斷。"""

import uuid

from sqlalchemy import ColumnElement, func, or_, select

from shared.db.pagination import PageParams, PageResult, paginate
from shared.db.session import db

from .model import Product, ProductStatusHistory
from .schema import ProductFilters, SuggestionField

SUGGESTION_LIMIT = 10


async def get(product_id: uuid.UUID) -> Product | None:
    return await db().scalar(
        select(Product).where(Product.id == product_id, Product.deleted_at.is_(None))
    )


async def lock(product_id: uuid.UUID) -> Product | None:
    return await db().scalar(
        select(Product)
        .where(Product.id == product_id, Product.deleted_at.is_(None))
        .with_for_update()
    )


def _conditions(filters: ProductFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = [Product.deleted_at.is_(None)]
    if filters.keyword:
        conditions.append(
            or_(
                Product.name.icontains(filters.keyword, autoescape=True),
                Product.sku.icontains(filters.keyword, autoescape=True),
                Product.serial_number.icontains(filters.keyword, autoescape=True),
            )
        )
    if filters.color:
        conditions.append(Product.color.icontains(filters.color, autoescape=True))
    exact = filters.model_dump(include={"brand_id", "category", "status", "year"})
    conditions += [
        getattr(Product, field) == value for field, value in exact.items() if value is not None
    ]
    return conditions


async def page(params: PageParams, filters: ProductFilters) -> PageResult[Product]:
    return await paginate(Product, params, where=_conditions(filters))


async def suggestions(field: SuggestionField, keyword: str) -> list[str]:
    column = getattr(Product, field)
    conditions = [Product.deleted_at.is_(None), func.trim(column) != ""]
    if keyword:
        conditions.append(column.icontains(keyword, autoescape=True))
    # 次數相同時最近用過的在前, 剛建檔的新型號才排得上來。
    statement = (
        select(column)
        .where(*conditions)
        .group_by(column)
        .order_by(func.count().desc(), func.max(Product.updated_at).desc(), column)
        .limit(SUGGESTION_LIMIT)
    )
    return list((await db().scalars(statement)).all())


async def history(product_id: uuid.UUID) -> list[ProductStatusHistory]:
    statement = (
        select(ProductStatusHistory)
        .where(ProductStatusHistory.product_id == product_id)
        .order_by(ProductStatusHistory.changed_at.desc(), ProductStatusHistory.id.desc())
    )
    return list((await db().scalars(statement)).all())
