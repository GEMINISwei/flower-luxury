from app.permissions import Permission
from shared.auth.permissions import PermissionSpec
from shared.i18n import LangText

_CATEGORY = LangText(zh="廠商", en="Vendors")

PERMISSIONS = (
    PermissionSpec(Permission.VENDORS_READ, LangText(zh="查看", en="View"), _CATEGORY),
    PermissionSpec(
        Permission.VENDORS_WRITE,
        LangText(zh="新增、修改與刪除", en="Create, edit and delete"),
        _CATEGORY,
        requires=frozenset({Permission.VENDORS_READ}),
    ),
)
