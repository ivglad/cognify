import os
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters

from handlers.commands import start, profile
from handlers.audio import handle_voice, handle_audio, handle_document

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

def main():

    if not TELEGRAM_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN не найден в переменных окружения")
        print("💡 Создайте .env файл и добавьте токен бота")
        return
    
    print("🤖 Запускаю Telegram бота...")
    
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("profile", profile))
    
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.AUDIO, handle_audio))
    app.add_handler(MessageHandler(filters.Document.AUDIO, handle_document))
    
    print("✅ Бот запущен и готов к работе!")
    print("🛑 Для остановки нажмите Ctrl+C")
    
    app.run_polling()

if __name__ == "__main__":
    main()