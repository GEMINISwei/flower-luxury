from shared.errors import ErrorSpec
from shared.i18n import LangText

PRODUCT_NOT_FOUND = ErrorSpec(
    404, "products.not_found", LangText(zh="商品不存在", en="Product not found")
)
PRODUCT_SOLD_LOCKED = ErrorSpec(
    409,
    "products.sold_locked",
    LangText(zh="已出售商品已鎖定，請先退回", en="Sold product is locked; return it first"),
)
PHOTO_NOT_FOUND = ErrorSpec(
    404, "products.photo_not_found", LangText(zh="照片不存在", en="Photo not found")
)
PHOTO_ORIGINAL_UNAVAILABLE = ErrorSpec(
    404,
    "products.photo_original_unavailable",
    LangText(zh="原圖不可用", en="Original photo unavailable"),
)
PHOTO_INVALID = ErrorSpec(
    422,
    "products.photo_invalid",
    LangText(
        zh="請選擇有效的 JPEG、PNG、WebP 或 HEIC 照片",
        en="Choose a valid JPEG, PNG, WebP or HEIC photo",
    ),
)
PHOTO_BATCH_SIZE = ErrorSpec(
    422,
    "products.photo_batch_size",
    LangText(
        zh="單次照片總容量不可超過 15MB，且檔案不可為空",
        en="Photo batch must be at most 15MB and files must not be empty",
    ),
)
