from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from iot_common.database.base import Base


class Incident(Base):
    __tablename__ = "incidents"

    __table_args__ = (
        CheckConstraint(
            "origin IN ('MANUAL', 'RANDOM')",
            name="ck_incident_origin",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'RESOLVED')",
            name="ck_incident_status",
        ),
        CheckConstraint(
            "resolution_type IN ('MANUAL', 'AUTOMATIC')",
            name="ck_resolution_type",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    server_id: Mapped[int | None] = mapped_column(
        ForeignKey("servers.id"),
        nullable=True,
        index=True,
    )

    origin: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(10),
        default="ACTIVE",
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    resolution_type: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )
