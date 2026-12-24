from shared.module import ModuleManifest

from .model import Vendor
from .permissions import PERMISSIONS
from .router import router

MODULE = ModuleManifest(
    name="vendors",
    routers=(router,),
    models=(Vendor,),
    permissions=PERMISSIONS,
)
