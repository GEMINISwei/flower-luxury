"""這裡的 docstring 會進 OpenAPI 與前端型別檔, 只寫給呼叫端看的說明。"""

import uuid
from typing import Annotated

from pydantic import BaseModel, StringConstraints

BrandName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class BrandCreate(BaseModel):
    name: BrandName


class BrandUpdate(BaseModel):
    name: BrandName
    is_active: bool


class BrandInfo(BaseModel):
    """品牌。`in_use` 是有沒有其他資料引用它, 有的話刪除只會停用。"""

    id: uuid.UUID
    name: str
    is_active: bool
    in_use: bool
