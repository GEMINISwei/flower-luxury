"""廠商的業務規則。

- 名稱去除首尾空白, 不分大小寫不可重複。
- 沒有詢價過的廠商可以刪除; 詢價過的改為停用, 即使詢價後來都刪除了也一樣。
"""

import uuid

from sqlalchemy.exc import IntegrityError

from shared.db.integrity import is_unique_violation
from shared.db.pagination import ItemList
from shared.db.session import db
from shared.errors import found

from . import repository
from .errors import VENDOR_NAME_EXISTS, VENDOR_NOT_FOUND
from .model import NAME_INDEX, Vendor
from .schema import VendorCreate, VendorInfo, VendorUpdate


async def _flush_unique_name() -> None:
    # 「名稱不分大小寫不可重複」由唯一索引判斷, 同時到的兩個請求也擋得住。
    try:
        await db().flush()
    except IntegrityError as error:
        if is_unique_violation(error, NAME_INDEX):
            raise VENDOR_NAME_EXISTS() from error
        raise


async def list_vendors(*, include_inactive: bool) -> ItemList[VendorInfo]:
    rows = await repository.list_all(include_inactive=include_inactive)
    return ItemList(items=[VendorInfo.model_validate(vendor) for vendor in rows])


async def create_vendor(data: VendorCreate) -> VendorInfo:
    vendor = Vendor(name=data.name, note=data.note)
    db().add(vendor)
    await _flush_unique_name()
    return VendorInfo.model_validate(vendor)


async def update_vendor(vendor_id: uuid.UUID, data: VendorUpdate) -> VendorInfo:
    vendor = found(await repository.lock(vendor_id), VENDOR_NOT_FOUND)
    vendor.name, vendor.note, vendor.is_active = data.name, data.note, data.is_active
    await _flush_unique_name()
    return VendorInfo.model_validate(vendor)


async def delete_vendor(vendor_id: uuid.UUID) -> VendorInfo:
    vendor = found(await repository.lock(vendor_id), VENDOR_NOT_FOUND)
    if vendor.has_quotes:
        vendor.is_active = False
        await db().flush()
        return VendorInfo.model_validate(vendor)
    info = VendorInfo.model_validate(vendor)
    await db().delete(vendor)
    await db().flush()
    return info
