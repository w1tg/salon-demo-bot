from aiogram import Router

from .start import router as start_router
from .booking import router as booking_router
from .services import router as services_router
from .faq import router as faq_router
from .contacts import router as contacts_router
from .feedback import router as feedback_router


def get_all_routers() -> list[Router]:
    return [
        start_router,
        booking_router,
        services_router,
        faq_router,
        contacts_router,
        feedback_router,
    ]
