"""
Обработчики команд телеграм бота
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.api_client import APIClient
from services.mcp_service import MCPService

api_client = APIClient()
mcp_service = MCPService()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик команды /start - регистрация пользователя
    """
    user = update.effective_user
    
    # Проверяем доступность API
    if not api_client.health_check():
        await update.message.reply_text(
            "❌ *Сервис временно недоступен*. Попробуйте позже.",
            parse_mode='Markdown'
        )
        return

    # Регистрируем или получаем пользователя
    result = api_client.register_user(user)

    print(result)
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка регистрации*: {result.get('message', 'Неизвестная ошибка')}",
            parse_mode='Markdown'
        )
        return

    user_data = result.get('data', {}).get('user', {})
    is_new_user = user_data.get('is_new_user', False)
    
    if is_new_user:
        welcome_message = f"""
🎉 *Добро пожаловать*, {user_data.get('name', 'пользователь')}!

Вы успешно зарегистрированы в системе.
👤 *Ваша роль*: {', '.join(user_data.get('roles', ['пользователь']))}

Теперь вы можете использовать все функции бота.
        """
    else:
        welcome_message = f"""
👋 *С возвращением*, {user_data.get('name', 'пользователь')}!

👤 *Ваша роль*: {', '.join(user_data.get('roles', ['пользователь']))}

Чем могу помочь?
        """
    
    await update.message.reply_text(welcome_message.strip(), parse_mode='Markdown')

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Показать профиль пользователя
    """
    user = update.effective_user
    
    result = api_client.get_user_info(str(user.id))
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            "❌ *Не удалось получить информацию о профиле*. Используйте /start для регистрации.",
            parse_mode='Markdown'
        )
        return
    
    user_data = result.get('data', {}).get('user', {})
    
    telegram_data = user_data.get('telegram_data', {})
    username = telegram_data.get('username', 'не указан')
    
    profile_message = f"""
👤 *Ваш профиль*:

📝 *Имя*: {user_data.get('name', 'Не указано')}
🆔 *ID*: {user_data.get('id', 'Неизвестно')}
📱 *Telegram*: @{username}
🌍 *Язык*: {telegram_data.get('language_code', 'не указан')}
🎭 *Роли*: {', '.join(user_data.get('roles', ['нет ролей']))}
🔐 *Разрешения*: {len(user_data.get('permissions', []))} шт.
    """
    
    await update.message.reply_text(profile_message.strip(), parse_mode='Markdown')

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик обычных сообщений - сначала пробуем MCP, потом fallback к обычной логике
    """
    user = update.effective_user
    message_text = update.message.text
    
    # Проверяем доступность API
    if not api_client.health_check():
        await update.message.reply_text(
            "❌ *Сервис временно недоступен*. Попробуйте позже.",
            parse_mode='Markdown'
        )
        return

    # Показываем статус "печатает" во время обработки
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    # Сначала пробуем обработать через MCP
    print(f"🔄 Обрабатываю сообщение от пользователя {user.id}: {message_text}")
    mcp_result = await mcp_service.process_message(str(user.id), message_text)
    
    if mcp_result is not None:
        # MCP функция выполнена успешно
        print("✅ MCP обработка успешна, выполняю действие")
        
        if mcp_result["action"] == "docs":
            # Используем существующую логику из команды /docs
            result = api_client.get_user_documents(mcp_result["telegram_id"])
            
            if not result.get('success'):
                await update.message.reply_text(
                    f"❌ *Ошибка*: {result.get('error', 'Не удалось получить список документов')}",
                    parse_mode='Markdown'
                )
                return
            
            documents = result.get('data', [])
            
            if not documents:
                await update.message.reply_text("📄 *У вас нет доступных документов*.", parse_mode='Markdown')
                return
            
            # Создаем inline кнопки для каждого документа (как в оригинальной команде /docs)
            keyboard = []
            for doc in documents:
                button_text = f"📄 {doc.get('title', doc.get('name', 'Без названия'))}"
                callback_data = f"doc_{doc['id']}"
                keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                "📚 *Ваши доступные документы*:\n\nВыберите документ для работы:",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
            
        elif mcp_result["action"] == "simple_response":
            # Простой текстовый ответ
            await update.message.reply_text(mcp_result["message"], parse_mode='Markdown')
            return
    
    # Fallback к обычной логике через API
    print("🔄 MCP не обработал сообщение, используем обычную логику")
    
    # Показываем статус "печатает" перед API запросом
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    result = api_client.send_message(str(user.id), message_text)
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось обработать сообщение')}",
            parse_mode='Markdown'
        )
        return
    
    # Отправляем ответ пользователю
    bot_response = result.get('data', {}).get('bot_response', 'Извините, не смог сформировать ответ.')
    await update.message.reply_text(bot_response, parse_mode='Markdown')

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Показать историю чата
    """
    user = update.effective_user
    
    # Получаем историю чата
    result = api_client.get_chat_history(str(user.id), limit=10)
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось получить историю чата')}",
            parse_mode='Markdown'
        )
        return
    
    history_data = result.get('data', {}).get('history', [])
    
    if not history_data:
        await update.message.reply_text("📝 *История чата пуста*.", parse_mode='Markdown')
        return
    
    # Формируем сообщение с историей
    history_message = "📝 *Последние сообщения*:\n\n"
    
    for record in reversed(history_data[-5:]):  # Показываем последние 5 сообщений
        user_msg = record['user_message'][:50] + ('...' if len(record['user_message']) > 50 else '')
        bot_msg = record['bot_response'][:50] + ('...' if len(record['bot_response']) > 50 else '')
        
        history_message += f"👤 *Вы*: {user_msg}\n"
        history_message += f"🤖 *Бот*: {bot_msg}\n"
        history_message += f"⏰ `{record['created_at'][:19].replace('T', ' ')}`\n\n"
    
    await update.message.reply_text(history_message.strip(), parse_mode='Markdown')

async def clear_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Очистить историю чата
    """
    user = update.effective_user
    
    # Очищаем историю чата
    result = api_client.clear_chat_history(str(user.id))
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось очистить историю чата')}",
            parse_mode='Markdown'
        )
        return
    
    await update.message.reply_text("🗑️ *История чата успешно очищена!*", parse_mode='Markdown')

async def context(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Показать контекст чата для LLM
    """
    user = update.effective_user
    
    # Получаем контекст чата
    result = api_client.get_chat_context(str(user.id), messages_count=5)
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось получить контекст чата')}",
            parse_mode='Markdown'
        )
        return
    
    context_data = result.get('data', {}).get('context', [])
    
    if not context_data:
        await update.message.reply_text("🤖 *Контекст чата пуст*.", parse_mode='Markdown')
        return
    
    # Формируем сообщение с контекстом
    context_message = "🤖 *Контекст чата для LLM*:\n\n"
    
    for i, message in enumerate(context_data[-10:]):  # Показываем последние 10 записей
        role_emoji = "👤" if message['role'] == 'user' else "🤖"
        content = message['content'][:100] + ('...' if len(message['content']) > 100 else '')
        context_message += f"{role_emoji} *{message['role']}*: `{content}`\n"
    
    await update.message.reply_text(context_message.strip(), parse_mode='Markdown')

async def docs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Показать список доступных документов с inline кнопками
    """
    user = update.effective_user
    
    # Получаем документы пользователя
    result = api_client.get_user_documents(str(user.id))
    
    if not result.get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось получить список документов')}",
            parse_mode='Markdown'
        )
        return
    
    documents = result.get('data', [])
    
    if not documents:
        await update.message.reply_text("📄 *У вас нет доступных документов*.", parse_mode='Markdown')
        return
    
    # Создаем inline кнопки для каждого документа
    keyboard = []
    for doc in documents:
        button_text = f"📄 {doc.get('title', doc.get('name', 'Без названия'))}"
        callback_data = f"doc_{doc['id']}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "📚 *Ваши доступные документы*:\n\nВыберите документ для работы:",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_document_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик нажатий на inline кнопки документов
    """
    query = update.callback_query
    await query.answer()
    
    # Извлекаем ID документа из callback_data
    if query.data.startswith('doc_'):
        doc_id = query.data.replace('doc_', '')
        
        # Пока просто показываем ID документа, позже можно добавить больше функций
        await query.edit_message_text(
            f"📄 *Выбран документ ID*: `{doc_id}`\n\n"
            f"Теперь вы можете задавать вопросы по этому документу в чате!",
            parse_mode='Markdown'
        )