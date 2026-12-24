from shared.errors import ErrorSpec
from shared.i18n import LangText

BRAND_NOT_FOUND = ErrorSpec(
    404, "brands.not_found", LangText(zh="品牌不存在", en="Brand not found")
)
BRAND_INACTIVE = ErrorSpec(
    409,
    "brands.inactive",
    LangText(zh="品牌已停用，請選擇其他品牌", en="Brand is inactive; choose another brand"),
)
BRAND_NAME_EXISTS = ErrorSpec(
    409, "brands.name_exists", LangText(zh="品牌名稱重複", en="Brand name already exists")
)
