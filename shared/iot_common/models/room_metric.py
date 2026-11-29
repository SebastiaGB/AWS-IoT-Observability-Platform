from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from iot_common.database.base import Base


class RoomMetric(Base):
    __tablename__ = "room_metrics"

    id: Mapped[int] = mapped_column(primary_key=True)

    room_id: Mapped[int] = mapped_column(
        ForeignKey("room.id"),
        default=1,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
    )

    temperature: Mapped[float]

    humidity: Mapped[float]

    power_consumption: Mapped[float]

    active_servers: Mapped[int]

    cooling_status: Mapped[bool]

    power_status: Mapped[bool]

    alert: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )
