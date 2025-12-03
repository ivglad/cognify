import asyncio
import logging

from aiogram import Bot, Dispatcher

from config import settings
from handlers import setup_routers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    logger.info("🤖 Запускаю Telegram бота...")

    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()

    dp.include_router(setup_routers())

    logger.info("✅ Бот запущен и готов к работе!")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
