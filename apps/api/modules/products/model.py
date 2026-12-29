import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Entity


class Product(Entity):
    __tablename__ = "products"

    sku: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    brand_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("brands.id", ondelete="RESTRICT"), index=True
    )
    category: Mapped[str]
    model_name: Mapped[str | None]
    serial_number: Mapped[str | None]
    color: Mapped[str | None]
    year: Mapped[int | None]
    #: 新臺幣, 整數。
    cost_price: Mapped[int]
    internal_note: Mapped[str | None]
    status: Mapped[str] = mapped_column(default="not_acquired", index=True)
    main_photo_id: Mapped[str | None]
    #: 帳號的 id。存字串而不是外鍵: 歷史紀錄不受帳號異動影響。
    created_by: Mapped[str]
    #: 空值代表建檔之後沒有人改過。
    updated_by: Mapped[str | None]
    #: 有值就是已刪除: 畫面上看不到, 資料與它引用的品牌都留著。
    deleted_at: Mapped[datetime | None]

    __table_args__ = (
        CheckConstraint("cost_price >= 0", name="product_cost_nonnegative"),
        CheckConstraint("year IS NULL OR year BETWEEN 1 AND 9999", name="product_year_range"),
        CheckConstraint("status IN ('not_acquired', 'sold')", name="product_status"),
        Index("ix_products_created_at_id", "created_at", "id"),
    )


class ProductStatusHistory(Entity):
    __tablename__ = "product_status_history"

    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    from_status: Mapped[str | None]
    to_status: Mapped[str]
    action: Mapped[str]
    reason: Mapped[str | None]
    changed_by: Mapped[str]
    #: 當時的帳號名稱, 之後改名或停用都不影響紀錄。
    operator_name: Mapped[str]
    changed_at: Mapped[datetime]


class ProductPhoto(Entity):
    __tablename__ = "product_photos"

    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    #: 上傳時的檔案, 一個位元組都不改。早期的照片沒有保留原圖, 是空值。
    original_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("uploaded_files.id"), unique=True
    )
    original_filename: Mapped[str | None]
    original_media_type: Mapped[str | None]
    #: 瀏覽用的大圖與各尺寸預覽。舊照片可能缺其中幾個, 第一次讀取時才產生。
    display_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("uploaded_files.id"), unique=True
    )
    preview_128_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("uploaded_files.id"), unique=True
    )
    preview_320_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("uploaded_files.id"), unique=True
    )
    preview_640_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("uploaded_files.id"), unique=True
    )
    sort_order: Mapped[int]
    uploaded_by: Mapped[str]

    __table_args__ = (
        CheckConstraint(
            "(original_id IS NULL AND original_filename IS NULL AND original_media_type IS NULL)"
            " OR (original_id IS NOT NULL AND original_filename IS NOT NULL"
            " AND original_media_type IS NOT NULL)",
            name="original_complete",
        ),
    )
