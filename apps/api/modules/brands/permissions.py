from app.permissions import Permission
from shared.auth.permissions import PermissionSpec
from shared.i18n import LangText

_CATEGORY = LangText(zh="品牌", en="Brands")

PERMISSIONS = (
    PermissionSpec(Permission.BRANDS_READ, LangText(zh="查看", en="View"), _CATEGORY),
    PermissionSpec(
        Permission.BRANDS_WRITE,
        LangText(zh="新增、修改與刪除", en="Create, edit and delete"),
        _CATEGORY,
        requires=frozenset({Permission.BRANDS_READ}),
    ),
)
