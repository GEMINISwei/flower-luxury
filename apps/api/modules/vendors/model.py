from sqlalchemy import Index, func
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Entity

NAME_INDEX = "uq_vendors_name_folded"


class Vendor(Entity):
    __tablename__ = "vendors"

    name: Mapped[str] = mapped_column()
    note: Mapped[str | None]
    is_active: Mapped[bool] = mapped_column(default=True)
    #: 曾經有過正式詢價。最後一筆詢價刪除後也不改回來, 這家廠商的識別要一直留著。
    has_quotes: Mapped[bool] = mapped_column(default=False)

    __table_args__ = (Index(NAME_INDEX, func.lower(name), unique=True),)
