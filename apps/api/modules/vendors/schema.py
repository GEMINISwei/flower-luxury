"""這裡的 docstring 會進 OpenAPI 與前端型別檔, 只寫給呼叫端看的說明。"""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

VendorName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class VendorCreate(BaseModel):
    name: VendorName
    note: str | None = None


class VendorUpdate(BaseModel):
    name: VendorName
    note: str | None
    is_active: bool


class VendorInfo(BaseModel):
    """廠商。`has_quotes` 是曾經有過正式詢價, 有的話刪除只會停用。"""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    note: str | None
    is_active: bool
    has_quotes: bool
