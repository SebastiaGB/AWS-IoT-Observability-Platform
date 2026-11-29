from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from iot_common.database.base import Base


class Server(Base):
    __tablename__ = "servers"

    __table_args__ = (
        CheckConstraint(
            "size IN ('SMALL', 'MEDIUM', 'LARGE')",
            name="ck_server_size",
        ),
        CheckConstraint(
            "status IN ('ON', 'OFF')",
            name="ck_server_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    size: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(3),
        default="ON",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
