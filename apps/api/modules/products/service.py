"""商品的業務規則。

- 建檔時固定產生 SKU 並記一筆歷程; 狀態從未收購開始, 只能經由詢價成交改變。
- 已出售的商品鎖定, 不能編輯或刪除。
- 刪除是軟刪除: 看不到, 但資料與它引用的品牌都留著。
"""

import secrets
import string
import uuid
from zoneinfo import ZoneInfo

from modules.brands.public import get_brand_names, require_usable_brand
from shared.auth.identity import Identity
from shared.db.base import utc_now
from shared.db.pagination import ItemList, Page, PageParams
from shared.db.session import db
from shared.errors import found

from . import repository
from .errors import PRODUCT_NOT_FOUND, PRODUCT_SOLD_LOCKED
from .model import Product, ProductStatusHistory
from .schema import (
    FieldSuggestions,
    ProductFilters,
    ProductForm,
    ProductInfo,
    StatusHistoryInfo,
    SuggestionField,
)

_SKU_ALPHABET = string.ascii_uppercase + string.digits


def generate_sku() -> str:
    suffix = "".join(secrets.choice(_SKU_ALPHABET) for _ in range(5))
    return f"LX{utc_now().astimezone(ZoneInfo('Asia/Taipei')):%Y%m%d}{suffix}"


async def _infos(products: list[Product]) -> list[ProductInfo]:
    brands = await get_brand_names(product.brand_id for product in products)
    return [
        ProductInfo(
            id=product.id,
            sku=product.sku,
            name=product.name,
            brand_id=product.brand_id,
            brand=brands[product.brand_id],
            category=product.category,
            model_name=product.model_name,
            serial_number=product.serial_number,
            color=product.color,
            year=product.year,
            cost_price=product.cost_price,
            internal_note=product.internal_note,
            status=product.status,
            main_photo_id=product.main_photo_id,
            created_by=product.created_by,
            updated_by=product.updated_by,
            created_at=product.created_at,
            updated_at=product.updated_at if product.updated_by else None,
        )
        for product in products
    ]


async def _info(product: Product) -> ProductInfo:
    return (await _infos([product]))[0]


async def lock_editable(product_id: uuid.UUID) -> Product:
    """鎖住要修改的商品; 已出售的不能改。"""
    product = found(await repository.lock(product_id), PRODUCT_NOT_FOUND)
    if product.status == "sold":
        raise PRODUCT_SOLD_LOCKED()
    return product


async def list_products(params: PageParams, filters: ProductFilters) -> Page[ProductInfo]:
    result = await repository.page(params, filters)
    return result.to_page(await _infos(result.items))


async def get_product(product_id: uuid.UUID) -> ProductInfo:
    return await _info(found(await repository.get(product_id), PRODUCT_NOT_FOUND))


async def create_product(data: ProductForm, *, actor: Identity) -> ProductInfo:
    await require_usable_brand(data.brand_id)
    product = Product(**data.model_dump(), sku=generate_sku(), created_by=str(actor.id))
    db().add(product)
    await db().flush()
    db().add(
        ProductStatusHistory(
            product_id=product.id,
            to_status=product.status,
            action="create",
            changed_by=str(actor.id),
            operator_name=actor.username,
            changed_at=product.created_at,
        )
    )
    await db().flush()
    return await _info(product)


async def update_product(
    product_id: uuid.UUID, data: ProductForm, *, actor: Identity
) -> ProductInfo:
    product = await lock_editable(product_id)
    await require_usable_brand(data.brand_id, current=product.brand_id)
    for field, value in data.model_dump().items():
        setattr(product, field, value)
    product.updated_by, product.updated_at = str(actor.id), utc_now()
    await db().flush()
    return await _info(product)


async def delete_product(product_id: uuid.UUID, *, actor: Identity) -> None:
    product = await lock_editable(product_id)
    product.deleted_at = product.updated_at = utc_now()
    product.updated_by = str(actor.id)
    await db().flush()


async def get_history(product_id: uuid.UUID) -> ItemList[StatusHistoryInfo]:
    found(await repository.get(product_id), PRODUCT_NOT_FOUND)
    rows = await repository.history(product_id)
    return ItemList(items=[StatusHistoryInfo.model_validate(row) for row in rows])


async def suggest(field: SuggestionField, keyword: str) -> FieldSuggestions:
    return FieldSuggestions(values=await repository.suggestions(field, keyword))
