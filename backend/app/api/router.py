from fastapi import APIRouter

from app.api.v1.chat import router as chat_router
from app.api.v1.discord_bot import router as discord_bot_router
from app.api.v1.health import router as health_router
from app.api.v1.integrations import router as integrations_router
from app.api.v1.memories import router as memories_router
from app.api.v1.memory_stream import router as memory_stream_router
from app.api.v1.workspaces import router as workspaces_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="/v1")
api_router.include_router(integrations_router, prefix="/v1")
api_router.include_router(workspaces_router, prefix="/v1")
api_router.include_router(discord_bot_router, prefix="/v1")
api_router.include_router(memories_router, prefix="/v1")
api_router.include_router(memory_stream_router, prefix="/v1")
api_router.include_router(chat_router, prefix="/v1")
