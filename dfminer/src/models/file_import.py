"""
DFMiner — File Import model.
Tracks uploaded files (csv, xlsx, xls) parsed into result_data for
export to reference tables or source tables.
"""
from sqlalchemy import Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from src.models.base import AuditMixin, Base, TimestampMixin, UUIDMixin

from sqlalchemy.orm import Mapped, mapped_column


class DFMinerFileImport(UUIDMixin, TimestampMixin, AuditMixin, Base):
    __tablename__ = "dfminer_file_imports"

    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_format: Mapped[str] = mapped_column(String(20), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="parsed")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    result_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    sheet_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    minio_object_key: Mapped[str | None] = mapped_column(String(500), nullable=True)

    uploaded_by: Mapped[str] = mapped_column(
        UUID(as_uuid=False), nullable=False, index=True,
    )

    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
