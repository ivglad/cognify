from aiogram import Router, F
from aiogram.types import Message

from services.api_client import api_client

router = Router()


@router.message(F.text)
async def handle_text_message(message: Message, tenant_id: int = None):
    """Обработка текстовых сообщений — запрос к AI"""
    if not await api_client.health_check():
        await message.answer("❌ *Сервис временно недоступен*. Попробуйте позже.", parse_mode="Markdown")
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    result = await api_client.send_message(str(message.from_user.id), message.text, tenant_id=tenant_id)

    if not result.get("data", {}).get("success"):
        await message.answer(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось обработать сообщение')}",
            parse_mode="Markdown",
        )
        return

    bot_response = result.get("data", {}).get("bot_response", "Извините, не смог сформировать ответ.")
    await message.answer(bot_response, parse_mode="Markdown")
