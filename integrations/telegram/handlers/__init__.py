from aiogram import Router

from .commands import register_handlers as register_commands
from .voice import register_handlers as register_voice
from .messages import register_handlers as register_messages


def setup_routers() -> Router:
    """Регистрация всех роутеров"""
    router = Router()

    # Порядок важен: команды и голос до текстовых сообщений
    register_commands(router)
    register_voice(router)
    register_messages(router)

    return router
