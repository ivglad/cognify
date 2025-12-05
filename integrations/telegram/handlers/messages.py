import os
import uuid
from pathlib import Path

from aiogram import Router, F
from aiogram.types import Message

from services.api_client import api_client

router = Router()

AUDIO_DIR = Path("/app/audio")


@router.message(F.voice)
async def handle_voice_message(message: Message):
    """Обработка голосовых сообщений"""
    if not await api_client.health_check():
        await message.answer("❌ *Сервис временно недоступен*. Попробуйте позже.", parse_mode="Markdown")
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    telegram_id = str(message.from_user.id)
    user_audio_dir = AUDIO_DIR / telegram_id
    user_audio_dir.mkdir(parents=True, exist_ok=True)

    file_name = f"{uuid.uuid4()}.ogg"
    file_path = user_audio_dir / file_name
    relative_path = f"{telegram_id}/{file_name}"

    file = await message.bot.get_file(message.voice.file_id)
    await message.bot.download_file(file.file_path, file_path)

    result = await api_client.store_audio(
        telegram_id=telegram_id,
        audio_path=relative_path,
        duration=message.voice.duration,
        file_size=message.voice.file_size,
        mime_type=message.voice.mime_type or "audio/ogg",
    )

    if not result.get("success", False):
        await message.answer(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось сохранить аудио')}",
            parse_mode="Markdown",
        )
        return

    await message.answer("🎤 Голосовое сообщение получено и сохранено.", parse_mode="Markdown")


@router.message(F.text)
async def handle_text_message(message: Message):
    """Обработка текстовых сообщений — запрос к AI"""
    if not await api_client.health_check():
        await message.answer("❌ *Сервис временно недоступен*. Попробуйте позже.", parse_mode="Markdown")
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    result = await api_client.send_message(str(message.from_user.id), message.text)

    if not result.get("data", {}).get("success"):
        await message.answer(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось обработать сообщение')}",
            parse_mode="Markdown",
        )
        return

    bot_response = result.get("data", {}).get("bot_response", "Извините, не смог сформировать ответ.")
    await message.answer(bot_response, parse_mode="Markdown")
