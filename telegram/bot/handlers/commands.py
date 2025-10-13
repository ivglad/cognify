"""
Обработчики команд телеграм бота
"""

from telegram import Update
from telegram.ext import ContextTypes
from services.api_client import APIClient

api_client = APIClient()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик команды /start - регистрация пользователя
    """
    user = update.effective_user
    
    # Проверяем доступность API
    if not api_client.health_check():
        await update.message.reply_text(
            "❌ Сервис временно недоступен. Попробуйте позже."
        )
        return

    # Регистрируем или получаем пользователя
    result = api_client.register_user(user)

    print(result)
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ Ошибка регистрации: {result.get('message', 'Неизвестная ошибка')}"
        )
        return

    user_data = result.get('data', {}).get('user', {})
    is_new_user = user_data.get('is_new_user', False)
    
    if is_new_user:
        welcome_message = f"""
🎉 Добро пожаловать, {user_data.get('name', 'пользователь')}!

Вы успешно зарегистрированы в системе.
👤 Ваша роль: {', '.join(user_data.get('roles', ['пользователь']))}

Теперь вы можете использовать все функции бота.
        """
    else:
        welcome_message = f"""
👋 С возвращением, {user_data.get('name', 'пользователь')}!

👤 Ваша роль: {', '.join(user_data.get('roles', ['пользователь']))}

Чем могу помочь?
        """
    
    await update.message.reply_text(welcome_message.strip())

async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Показать профиль пользователя
    """
    user = update.effective_user
    
    result = api_client.get_user_info(str(user.id))
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            "❌ Не удалось получить информацию о профиле. Используйте /start для регистрации."
        )
        return
    
    user_data = result.get('data', {}).get('user', {})
    
    telegram_data = user_data.get('telegram_data', {})
    username = telegram_data.get('username', 'не указан')
    
    profile_message = f"""
👤 Ваш профиль:

📝 Имя: {user_data.get('name', 'Не указано')}
🆔 ID: {user_data.get('id', 'Неизвестно')}
📱 Telegram: @{username}
🌍 Язык: {telegram_data.get('language_code', 'не указан')}
🎭 Роли: {', '.join(user_data.get('roles', ['нет ролей']))}
🔐 Разрешения: {len(user_data.get('permissions', []))} шт.
    """
    
    await update.message.reply_text(profile_message.strip())