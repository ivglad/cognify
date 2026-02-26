import uuid
from pathlib import Path

from aiogram import Router, F
from aiogram.types import Message

from services.api_client import api_client
from utils.markdown import escape_markdown


TENANTS_DIR = Path("/app/tenants")


async def handle_voice(message: Message, tenant_id: int = None):
    """Обработка голосовых сообщений — транскрибация и ответ от AI"""
    try:
        if not await api_client.health_check():
            await message.answer("❌ *Сервис временно недоступен*.", parse_mode="Markdown")
            return

        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

        telegram_id = str(message.from_user.id)
        # Per-tenant структура: /app/tenants/{tenant_id}/audio/{telegram_id}/
        tenant_str = str(tenant_id) if tenant_id else "default"
        user_audio_dir = TENANTS_DIR / tenant_str / "audio" / telegram_id
        user_audio_dir.mkdir(parents=True, exist_ok=True)

        file_name = f"{uuid.uuid4()}.ogg"
        file_path = user_audio_dir / file_name
        # Относительный путь для backend: {tenant_id}/audio/{telegram_id}/{filename}
        relative_path = f"{tenant_str}/audio/{telegram_id}/{file_name}"

        file = await message.bot.get_file(message.voice.file_id)
        await message.bot.download_file(file.file_path, file_path)

        # Увеличиваем таймаут для транскрибации + RAG
        result = await api_client.store_audio(
            telegram_id=telegram_id,
            audio_path=relative_path,
            duration=message.voice.duration,
            file_size=message.voice.file_size,
            mime_type=message.voice.mime_type or "audio/ogg",
            tenant_id=tenant_id,
        )

        data = result.get("data", result)
        if not data.get("success", False):
            error_msg = result.get("error") or result.get("message") or "Не удалось обработать аудио"

            if "не найден" in error_msg.lower():
                error_msg = "Вы не зарегистрированы в этой организации. Используйте /start для регистрации."

            await message.answer(f"❌ *Ошибка*: {error_msg}", parse_mode="Markdown")
            return

        bot_response = data.get("bot_response", "")
        if bot_response:
            safe_response = escape_markdown(bot_response)
            await message.answer(safe_response, parse_mode="Markdown")
        else:
            user_message = data.get("user_message", "")
            if user_message:
                safe_message = escape_markdown(user_message)
                await message.answer(f"🎤 _{safe_message}_\n\nНе удалось получить ответ.", parse_mode="Markdown")
            else:
                await message.answer("🎤 Не удалось распознать голосовое сообщение.", parse_mode="Markdown")

    except Exception as e:
        error_text = escape_markdown(str(e))
        await message.answer(f"❌ *Ошибка обработки голосового*: {error_text}", parse_mode="Markdown")


async def handle_audio(message: Message, tenant_id: int = None):
    """Обработка аудио файлов"""
    try:
        if not await api_client.health_check():
            await message.answer("❌ *Сервис временно недоступен*.", parse_mode="Markdown")
            return

        await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")

        telegram_id = str(message.from_user.id)
        tenant_str = str(tenant_id) if tenant_id else "default"
        user_audio_dir = TENANTS_DIR / tenant_str / "audio" / telegram_id
        user_audio_dir.mkdir(parents=True, exist_ok=True)

        ext = ".mp3"
        if message.audio.mime_type:
            mime_map = {"audio/ogg": ".ogg", "audio/wav": ".wav", "audio/m4a": ".m4a"}
            ext = mime_map.get(message.audio.mime_type, ".mp3")

        file_name = f"{uuid.uuid4()}{ext}"
        file_path = user_audio_dir / file_name
        relative_path = f"{tenant_str}/audio/{telegram_id}/{file_name}"

        file = await message.bot.get_file(message.audio.file_id)
        await message.bot.download_file(file.file_path, file_path)

        result = await api_client.store_audio(
            telegram_id=telegram_id,
            audio_path=relative_path,
            duration=message.audio.duration,
            file_size=message.audio.file_size,
            mime_type=message.audio.mime_type or "audio/mpeg",
            tenant_id=tenant_id,
        )

        # Laravel Resource оборачивает в data
        data = result.get("data", result)
        if not data.get("success", False):
            await message.answer(
                f"❌ *Ошибка*: {result.get('message', 'Не удалось сохранить аудио')}",
                parse_mode="Markdown",
            )
            return

        await message.answer("🎵 Аудио файл получен и сохранён.", parse_mode="Markdown")

    except Exception as e:
        await message.answer(f"❌ *Ошибка обработки аудио*: {e}", parse_mode="Markdown")


def register_handlers(router: Router):
    """Регистрация обработчиков голоса"""
    router.message.register(handle_voice, F.voice)
    router.message.register(handle_audio, F.audio)
