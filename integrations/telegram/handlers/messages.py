from aiogram import Router, F
from aiogram.types import Message

from services.api_client import api_client
from utils.markdown import escape_markdown


async def handle_text_message(message: Message, tenant_id: int = None):
    """Обработка текстовых сообщений — запрос к AI"""
    if not await api_client.health_check():
        await message.answer("❌ *Сервис временно недоступен*. Попробуйте позже.", parse_mode="Markdown")
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    result = await api_client.send_message(str(message.from_user.id), message.text, tenant_id=tenant_id)
    data = result.get("data", result)

    if not data.get("success", False):
        error_msg = result.get("error") or result.get("message") or "Не удалось обработать сообщение"

        if "не найден" in error_msg.lower() or "not found" in error_msg.lower():
            error_msg = "Вы не зарегистрированы в этой организации. Используйте /start для регистрации."

        await message.answer(f"❌ *Ошибка*: {error_msg}", parse_mode="Markdown")
        return

    bot_response = data.get("bot_response", "Извините, не смог сформировать ответ.")
    
    # Экранируем Markdown для безопасной отправки
    safe_response = escape_markdown(bot_response)
    await message.answer(safe_response, parse_mode="Markdown")


def register_handlers(router: Router):
    """Регистрация обработчиков сообщений"""
    router.message.register(handle_text_message, F.text)

