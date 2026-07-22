from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.time_slot import TimeSlot
    from app.models.user import User


class Booking(Base):
    __tablename__ = "bookings"

    __table_args__ = (
        UniqueConstraint(
            "time_slot_id", "booking_date", name="uq_bookings_time_slot_date"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )

    time_slot_id: Mapped[int] = mapped_column(
        ForeignKey("time_slots.id"), nullable=False, index=True
    )

    booking_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="bookings")

    time_slot: Mapped["TimeSlot"] = relationship(back_populates="bookings")
