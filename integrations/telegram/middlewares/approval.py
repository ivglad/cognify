import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery, TelegramObject
from services.api_client import api_client

logger = logging.getLogger(__name__)

class ApprovalMiddleware(BaseMiddleware):
    """Мидлварь для проверки одобрения пользователя"""
    
    def __init__(self, tenant_id: int):
        self.tenant_id = tenant_id
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        # Инферкция tenant_id
        data["tenant_id"] = self.tenant_id

        # Работаем только с Message и CallbackQuery
        if not isinstance(event, (Message, CallbackQuery)):
            return await handler(event, data)

        user = data.get("event_from_user") or event.from_user
        if not user:
            return await handler(event, data)

        # Пропускаем /start для регистрации
        if isinstance(event, Message) and event.text and event.text.startswith("/start"):
            return await handler(event, data)

        try:
            logger.info(f"🔍 Проверка доступа для user_id={user.id}, tenant_id={self.tenant_id}")
            result = await api_client.get_user_info(str(user.id), tenant_id=self.tenant_id)

            # API возвращает {"data": {"success": true, "user": {...}}} или {"success": false, "message": "..."}
            api_data = result.get("data", result)
            
            if api_data.get("success"):
                user_data = api_data.get("user", {})
                is_approved = user_data.get("is_approved", False)
                is_super_admin = user_data.get("is_super_admin", False)
                roles = user_data.get("roles", [])

                logger.info(f"👤 User {user.id}: approved={is_approved}, super_admin={is_super_admin}, roles={roles}")

                # Разрешаем доступ администраторам
                if is_super_admin or any(role in roles for role in ["admin", "админ"]):
                    return await handler(event, data)

                # Блокируем неодобренных
                if not is_approved:
                    logger.warning(f"🚫 Доступ запрещен для user_id={user.id} (ожидает одобрения)")
                    text = "🚫 *Доступ запрещен*\n\nВаш аккаунт ожидает подтверждения администратором."
                    
                    if isinstance(event, Message):
                        await event.answer(text, parse_mode="Markdown")
                    elif isinstance(event, CallbackQuery):
                        await event.answer("🚫 Ожидайте одобрения администратором", show_alert=True)
                    return

                # Одобренный пользователь — пропускаем
                return await handler(event, data)

            # API вернул success=False — пользователь не найден (404) или ошибка
            logger.warning(f"⚠️ Пользователь {user.id} не найден в БД: {result}")
            text = "🚫 *Доступ запрещен*\n\nСначала зарегистрируйтесь командой /start"
            if isinstance(event, Message):
                await event.answer(text, parse_mode="Markdown")
            elif isinstance(event, CallbackQuery):
                await event.answer("🚫 Сначала зарегистрируйтесь: /start", show_alert=True)
            return

        except Exception as e:
            logger.error(f"❌ Ошибка в ApprovalMiddleware: {e}", exc_info=True)
            # Fail-close: при ошибке блокируем доступ
            text = "⚠️ *Ошибка проверки доступа*\n\nПопробуйте позже."
            if isinstance(event, Message):
                await event.answer(text, parse_mode="Markdown")
            elif isinstance(event, CallbackQuery):
                await event.answer("⚠️ Ошибка проверки доступа", show_alert=True)
            return
