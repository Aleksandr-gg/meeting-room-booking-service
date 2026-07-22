from datetime import date, time

from pydantic import BaseModel


class AvailabilitySlotRead(BaseModel):
    time_slot_id: int
    start_time: time
    end_time: time
    is_available: bool


class RoomAvailabilityRead(BaseModel):
    room_id: int
    room_name: str
    description: str | None
    slots: list[AvailabilitySlotRead]


class AvailabilityRead(BaseModel):
    booking_date: date
    rooms: list[RoomAvailabilityRead]
