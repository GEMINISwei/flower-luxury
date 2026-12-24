from sqlalchemy import Index, func
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Entity

NAME_INDEX = "uq_brands_name_folded"


class Brand(Entity):
    __tablename__ = "brands"

    name: Mapped[str] = mapped_column()
    is_active: Mapped[bool] = mapped_column(default=True)

    __table_args__ = (Index(NAME_INDEX, func.lower(name), unique=True),)
