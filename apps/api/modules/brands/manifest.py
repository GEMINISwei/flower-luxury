from shared.module import ModuleManifest

from .model import Brand
from .permissions import PERMISSIONS
from .router import router

MODULE = ModuleManifest(
    name="brands",
    routers=(router,),
    models=(Brand,),
    permissions=PERMISSIONS,
)
