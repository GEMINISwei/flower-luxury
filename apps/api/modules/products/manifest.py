from shared.module import ModuleManifest

from .model import Product, ProductStatusHistory
from .permissions import PERMISSIONS
from .router import router

MODULE = ModuleManifest(
    name="products",
    routers=(router,),
    models=(Product, ProductStatusHistory),
    permissions=PERMISSIONS,
)
