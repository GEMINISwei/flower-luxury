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
