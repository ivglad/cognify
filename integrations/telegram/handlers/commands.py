from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from services.api_client import api_client


async def cmd_start(message: Message, tenant_id: int = None):
    """Регистрация пользователя"""
    if not await api_client.health_check():
        await message.answer("❌ *Сервис временно недоступен*. Попробуйте позже.", parse_mode="Markdown")
        return

    result = await api_client.register_user(message.from_user, tenant_id=tenant_id)

    if not result.get("data", {}).get("success"):
        await message.answer(
            f"❌ *Ошибка регистрации*: {result.get('message', 'Неизвестная ошибка')}",
            parse_mode="Markdown",
        )
        return

    user_data = result.get("data", {}).get("user", {})
    is_new = user_data.get("is_new_user", False)
    is_approved = user_data.get("is_approved", False)
    is_super_admin = user_data.get("is_super_admin", False)
    name = user_data.get("name", "пользователь")
    roles_list = user_data.get("roles", ["пользователь"])
    roles = ", ".join(roles_list)

    # Администраторов не блокируем даже если is_approved=False
    if not is_approved and not is_super_admin and "админ" not in roles_list and "admin" not in roles_list:
        await message.answer(
            f"✅ *Заявка принята*, {name}!\n\nВаш аккаунт создан. Ожидайте подтверждения администратором для доступа к функциям.",
            parse_mode="Markdown"
        )
        return

    if is_new:
        text = f"🎉 *Добро пожаловать*, {name}!\n\nВы успешно зарегистрированы.\n👤 *Роль*: {roles}"
    else:
        text = f"👋 *С возвращением*, {name}!\n\n👤 *Роль*: {roles}\n\nЧем могу помочь?"

    await message.answer(text, parse_mode="Markdown")


async def cmd_profile(message: Message, tenant_id: int = None):
    """Профиль пользователя"""
    result = await api_client.get_user_info(str(message.from_user.id), tenant_id=tenant_id)

    if not result.get("data", {}).get("success"):
        await message.answer(
            "❌ *Не удалось получить профиль*. Используйте /start для регистрации.",
            parse_mode="Markdown",
        )
        return

    user_data = result.get("data", {}).get("user", {})
    tg_data = user_data.get("telegram_data", {})

    text = f"""👤 *Ваш профиль*:

📝 *Имя*: {user_data.get('name', 'Не указано')}
🆔 *ID*: {user_data.get('id', 'Неизвестно')}
📱 *Telegram*: @{tg_data.get('username', 'не указан')}
🌍 *Язык*: {tg_data.get('language_code', 'не указан')}
🎭 *Роли*: {', '.join(user_data.get('roles', ['нет ролей']))}"""

    await message.answer(text, parse_mode="Markdown")


async def cmd_docs(message: Message, tenant_id: int = None):
    """Список документов пользователя"""
    result = await api_client.get_user_documents(str(message.from_user.id), tenant_id=tenant_id)

    if not result.get("success"):
        await message.answer(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось получить документы')}",
            parse_mode="Markdown",
        )
        return

    documents = result.get("data", [])

    if not documents:
        await message.answer("📄 *У вас нет доступных документов*.", parse_mode="Markdown")
        return

    keyboard = []
    for doc in documents:
        title = doc.get("title", doc.get("name", "Без названия"))
        keyboard.append([InlineKeyboardButton(text=f"📄 {title}", callback_data=f"doc_{doc['id']}")])

    await message.answer(
        "📚 *Ваши документы*:\n\nВыберите документ:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode="Markdown",
    )


async def handle_document_callback(callback: CallbackQuery):
    """Обработка выбора документа"""
    doc_id = callback.data.replace("doc_", "")
    await callback.answer()
    await callback.message.edit_text(
        f"📄 *Выбран документ ID*: `{doc_id}`\n\nТеперь можете задавать вопросы по этому документу!",
        parse_mode="Markdown",
    )


def register_handlers(router: Router):
    """Регистрация обработчиков команд"""
    router.message.register(cmd_start, Command("start"))
    router.message.register(cmd_profile, Command("profile"))
    router.message.register(cmd_docs, Command("docs"))
    router.callback_query.register(handle_document_callback, lambda c: c.data and c.data.startswith("doc_"))
