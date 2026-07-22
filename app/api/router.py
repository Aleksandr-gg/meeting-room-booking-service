from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.availability import router as availability_router
from app.api.v1.bookings import router as bookings_router
from app.api.v1.health import router as health_router
from app.api.v1.rooms import router as rooms_router
from app.api.v1.time_slots import router as time_slots_router
from app.api.v1.users import router as users_router

api_router = APIRouter()

api_router.include_router(health_router, tags=["Health"])

api_router.include_router(users_router, tags=["Users"])

api_router.include_router(auth_router, tags=["Authentication"])

api_router.include_router(rooms_router, tags=["Rooms"])

api_router.include_router(time_slots_router, tags=["Time Slots"])

api_router.include_router(bookings_router, tags=["Bookings"])

api_router.include_router(availability_router, tags=["Availability"])
