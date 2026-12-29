"""這裡的 docstring 會進 OpenAPI 與前端型別檔, 只寫給呼叫端看的說明。"""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

type ProductStatus = Literal["not_acquired", "sold"]
type ProductCategory = Literal["鞋子", "配飾", "皮件", "包包", "帽子", "衣服", "其他"]
type PhotoSize = Literal["128", "320", "640", "full"]
type SuggestionField = Literal["name", "model_name", "serial_number", "color"]

#: PostgreSQL integer 的上限。
MAX_COST = 2147483647


class ProductForm(BaseModel):
    """商品可以由使用者填寫的欄位, 建檔與修改共用。`cost_price` 是新臺幣整數。"""

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    brand_id: uuid.UUID
    category: ProductCategory
    model_name: str | None = None
    serial_number: str | None = None
    color: str | None = None
    year: Annotated[int, Field(ge=1, le=9999)] | None = None
    cost_price: Annotated[int, Field(ge=0, le=MAX_COST)]
    internal_note: str | None = None


class ProductFilters(BaseModel):
    """`keyword` 比對名稱、SKU 與序號, `color` 比對部分文字, 其餘要完全相同。"""

    keyword: str | None = None
    brand_id: uuid.UUID | None = None
    category: ProductCategory | None = None
    status: ProductStatus | None = None
    color: str | None = None
    year: Annotated[int, Field(ge=1, le=9999)] | None = None


class ProductInfo(BaseModel):
    """商品。`updated_at` 與 `updated_by` 在建檔之後沒有人改過時是空值。"""

    id: uuid.UUID
    sku: str
    name: str
    brand_id: uuid.UUID
    brand: str
    category: ProductCategory
    model_name: str | None
    serial_number: str | None
    color: str | None
    year: int | None
    cost_price: int
    internal_note: str | None
    status: ProductStatus
    main_photo_id: uuid.UUID | None
    created_by: str
    updated_by: str | None
    created_at: datetime
    updated_at: datetime | None


class FieldSuggestions(BaseModel):
    """欄位在既有商品中用過的值, 使用次數多的在前。"""

    values: list[str]


class StatusHistoryInfo(BaseModel):
    """一次狀態變動。`operator_name` 是當時的帳號名稱。"""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    from_status: ProductStatus | None
    to_status: ProductStatus
    action: str
    reason: str | None
    changed_by: str
    operator_name: str
    changed_at: datetime


class PhotoInfo(BaseModel):
    """商品的一張照片。`has_original` 是假時只能瀏覽, 不能下載原圖。"""

    id: uuid.UUID
    is_main: bool
    sort_order: int
    has_original: bool


class MainPhotoForm(BaseModel):
    photo_id: uuid.UUID
