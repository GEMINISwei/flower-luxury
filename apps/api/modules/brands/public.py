"""brands 模組對外的介面。其他模組只能 import 這個檔案。"""

import uuid
from collections.abc import Iterable

from shared.errors import found

from . import repository
from .errors import BRAND_INACTIVE, BRAND_NOT_FOUND


async def get_brand_names(brand_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, str]:
    """批次取得品牌名稱, 停用的也算。"""
    return await repository.names(brand_ids)


async def require_usable_brand(brand_id: uuid.UUID, *, current: uuid.UUID | None = None) -> None:
    """確認可以引用這個品牌。停用的品牌只有原本就引用它的資料 (`current`) 能保留。"""
    brand = found(await repository.lock_shared(brand_id), BRAND_NOT_FOUND)
    if not brand.is_active and brand_id != current:
        raise BRAND_INACTIVE()
