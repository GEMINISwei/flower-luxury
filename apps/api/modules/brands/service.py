"""品牌的業務規則。

- 名稱去除首尾空白, 不分大小寫不可重複。
- 沒有任何資料引用的品牌可以刪除; 被引用過的改為停用, 既有的資料才留得住品牌名稱。
"""

import uuid

from sqlalchemy.exc import IntegrityError

from shared.db.integrity import is_unique_violation
from shared.db.pagination import ItemList
from shared.db.session import db
from shared.errors import found

from . import repository
from .errors import BRAND_NAME_EXISTS, BRAND_NOT_FOUND
from .model import NAME_INDEX, Brand
from .schema import BrandCreate, BrandInfo, BrandUpdate


def _info(brand: Brand, *, in_use: bool) -> BrandInfo:
    return BrandInfo(id=brand.id, name=brand.name, is_active=brand.is_active, in_use=in_use)


async def _flush_unique_name() -> None:
    # 「名稱不分大小寫不可重複」由唯一索引判斷, 同時到的兩個請求也擋得住。
    try:
        await db().flush()
    except IntegrityError as error:
        if is_unique_violation(error, NAME_INDEX):
            raise BRAND_NAME_EXISTS() from error
        raise


async def list_brands(*, include_inactive: bool) -> ItemList[BrandInfo]:
    rows = await repository.list_all(include_inactive=include_inactive)
    return ItemList(items=[_info(brand, in_use=in_use) for brand, in_use in rows])


async def create_brand(data: BrandCreate) -> BrandInfo:
    brand = Brand(name=data.name)
    db().add(brand)
    await _flush_unique_name()
    return _info(brand, in_use=False)


async def update_brand(brand_id: uuid.UUID, data: BrandUpdate) -> BrandInfo:
    brand = found(await repository.lock(brand_id), BRAND_NOT_FOUND)
    brand.name, brand.is_active = data.name, data.is_active
    await _flush_unique_name()
    return _info(brand, in_use=await repository.is_in_use(brand_id))


async def delete_brand(brand_id: uuid.UUID) -> BrandInfo:
    # 先鎖住這一列: 新的引用要等這裡結束, 判斷完「沒有人用」到刪除之間不會被插隊。
    brand = found(await repository.lock(brand_id), BRAND_NOT_FOUND)
    if await repository.is_in_use(brand_id):
        brand.is_active = False
        await db().flush()
        return _info(brand, in_use=True)
    info = _info(brand, in_use=False)
    await db().delete(brand)
    await db().flush()
    return info
