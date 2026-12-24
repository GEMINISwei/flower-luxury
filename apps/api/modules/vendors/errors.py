from shared.errors import ErrorSpec
from shared.i18n import LangText

VENDOR_NOT_FOUND = ErrorSpec(
    404, "vendors.not_found", LangText(zh="廠商不存在", en="Vendor not found")
)
VENDOR_NAME_EXISTS = ErrorSpec(
    409, "vendors.name_exists", LangText(zh="廠商名稱重複", en="Vendor name already exists")
)
