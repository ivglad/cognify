import os
from aiogram import Router, F
from aiogram.types import Message

from services.api_client import api_client
from services.speechkit import speechkit_service

router = Router()

DOWNLOADS_DIR = "downloads"


async def process_voice_message(message: Message, transcript: str):
    """Обработка транскрибированного текста через AI"""
    if not await api_client.health_check():
        await message.answer("❌ *Сервис временно недоступен*.", parse_mode="Markdown")
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

    result = await api_client.send_message(str(message.from_user.id), transcript)

    if not result.get("data", {}).get("success"):
        await message.answer(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось обработать')}",
            parse_mode="Markdown",
        )
        return

    bot_response = result.get("data", {}).get("bot_response", "Не смог сформировать ответ.")
    await message.answer(bot_response, parse_mode="Markdown")


@router.message(F.voice)
async def handle_voice(message: Message):
    """Обработка голосовых сообщений"""
    try:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

        os.makedirs(DOWNLOADS_DIR, exist_ok=True)
        file_path = f"{DOWNLOADS_DIR}/{message.voice.file_id}.ogg"

        file = await message.bot.get_file(message.voice.file_id)
        await message.bot.download_file(file.file_path, file_path)

        transcript = await speechkit_service.transcribe(file_path)

        try:
            os.remove(file_path)
        except OSError:
            pass

        await process_voice_message(message, transcript)

    except Exception as e:
        await message.answer(f"❌ *Ошибка обработки голосового*: {e}", parse_mode="Markdown")


@router.message(F.audio)
async def handle_audio(message: Message):
    """Обработка аудио файлов"""
    try:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

        os.makedirs(DOWNLOADS_DIR, exist_ok=True)

        ext = ".mp3"
        if message.audio.mime_type:
            mime_map = {"audio/ogg": ".ogg", "audio/wav": ".wav", "audio/m4a": ".m4a"}
            ext = mime_map.get(message.audio.mime_type, ".mp3")

        file_path = f"{DOWNLOADS_DIR}/{message.audio.file_id}{ext}"

        file = await message.bot.get_file(message.audio.file_id)
        await message.bot.download_file(file.file_path, file_path)

        transcript = await speechkit_service.transcribe(file_path)

        try:
            os.remove(file_path)
        except OSError:
            pass

        await process_voice_message(message, transcript)

    except Exception as e:
        await message.answer(f"❌ *Ошибка обработки аудио*: {e}", parse_mode="Markdown")


@router.message(F.document)
async def handle_audio_document(message: Message):
    """Обработка аудио файлов, отправленных как документы"""
    audio_mimes = ["audio/mpeg", "audio/mp3", "audio/wav", "audio/ogg", "audio/m4a", "audio/aac", "audio/flac"]

    if message.document.mime_type not in audio_mimes:
        await message.answer("📄 *Этот файл не аудио*. Отправьте голосовое или аудио.", parse_mode="Markdown")
        return

    try:
        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

        os.makedirs(DOWNLOADS_DIR, exist_ok=True)

        ext = os.path.splitext(message.document.file_name or "")[1] or ".mp3"
        file_path = f"{DOWNLOADS_DIR}/{message.document.file_id}{ext}"

        file = await message.bot.get_file(message.document.file_id)
        await message.bot.download_file(file.file_path, file_path)

        transcript = await speechkit_service.transcribe(file_path)

        try:
            os.remove(file_path)
        except OSError:
            pass

        await process_voice_message(message, transcript)

    except Exception as e:
        await message.answer(f"❌ *Ошибка обработки документа*: {e}", parse_mode="Markdown")
