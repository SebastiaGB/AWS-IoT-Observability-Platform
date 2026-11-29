from sqlalchemy import Boolean, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from iot_common.database.base import Base


class Room(Base):
    __tablename__ = "room"

    __table_args__ = (
        CheckConstraint("id = 1", name="ck_single_room"),
        CheckConstraint(
            "incident_mode IN ('MANUAL', 'RANDOM')",
            name="ck_incident_mode",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        default=1,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    incident_mode: Mapped[str] = mapped_column(
        String(10),
        default="MANUAL",
    )

    cooling_status: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    power_status: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )
