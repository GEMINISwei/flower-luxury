from shared.module import ModuleManifest

from .model import Product, ProductPhoto, ProductStatusHistory
from .permissions import PERMISSIONS
from .router import router

MODULE = ModuleManifest(
    name="products",
    routers=(router,),
    models=(Product, ProductPhoto, ProductStatusHistory),
    permissions=PERMISSIONS,
)
