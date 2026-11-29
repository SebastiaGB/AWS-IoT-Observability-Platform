from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from iot_common.database.base import Base


class ServerMetric(Base):
    __tablename__ = "server_metrics"

    __table_args__ = (
        Index(
            "ix_server_metrics_server_timestamp",
            "server_id",
            "timestamp",
        ),
        CheckConstraint(
            "operational_status IN ('ON', 'OFF')",
            name="ck_operational_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id"),
        nullable=False,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    cpu_usage: Mapped[float]

    ram_usage: Mapped[float]

    storage_usage: Mapped[float]

    operational_status: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
    )

    alert: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )
