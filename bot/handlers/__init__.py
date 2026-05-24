from bot.handlers.start import router as start_router
from bot.handlers.action import router as action_router
from bot.handlers.verification import router as verification_router
from bot.handlers.admin import router as admin_router

all_routers = [start_router, action_router, verification_router, admin_router]
