from aiogram import Router

from .commands import router as commands_router
from .voice import router as voice_router
from .messages import router as messages_router


def setup_routers() -> Router:
    """Регистрация всех роутеров"""
    router = Router()

    # Порядок важен: команды и голос до текстовых сообщений
    router.include_router(commands_router)
    router.include_router(voice_router)
    router.include_router(messages_router)

    return router
