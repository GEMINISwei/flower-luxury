from app.permissions import Permission
from shared.auth.permissions import PermissionSpec
from shared.i18n import LangText

_CATEGORY = LangText(zh="商品", en="Products")

PERMISSIONS = (
    PermissionSpec(
        Permission.PRODUCTS_READ,
        LangText(zh="查看", en="View"),
        _CATEGORY,
        # 商品頁要列出品牌與廠商的名稱。
        requires=frozenset({Permission.BRANDS_READ, Permission.VENDORS_READ}),
    ),
    PermissionSpec(
        Permission.PRODUCTS_WRITE,
        LangText(zh="新增、修改與刪除", en="Create, edit and delete"),
        _CATEGORY,
        requires=frozenset({Permission.PRODUCTS_READ}),
    ),
)
