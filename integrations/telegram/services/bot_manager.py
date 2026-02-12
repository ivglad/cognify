import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from handlers import setup_routers
from services.api_client import api_client

logger = logging.getLogger(__name__)


@dataclass
class BotConfig:
    """Конфигурация бота"""
    id: int
    tenant_id: int
    tenant_slug: str
    token: str
    username: Optional[str] = None


from middlewares.approval import ApprovalMiddleware

class BotWorker:
    """Воркер для одного бота"""

    def __init__(self, config: BotConfig):
        self.config = config
        self.bot = Bot(
            token=config.token,
            default=DefaultBotProperties(parse_mode="Markdown")
        )
        self.dp = Dispatcher()
        self._setup_handlers()
        self._running = False

    def _setup_handlers(self):
        """Настройка handlers с контекстом tenant"""
        # Используем outer_middleware для проверки ДО фильтров
        self.dp.message.outer_middleware(ApprovalMiddleware(tenant_id=self.config.tenant_id))
        self.dp.callback_query.outer_middleware(ApprovalMiddleware(tenant_id=self.config.tenant_id))
        
        router = setup_routers()
        self.dp.include_router(router)

    async def start(self):
        """Запуск polling для этого бота"""
        self._running = True
        logger.info(f"🤖 Запускаю бота для tenant {self.config.tenant_slug} (@{self.config.username})")

        try:
            # Получаем информацию о боте и обновляем username
            bot_info = await self.bot.get_me()

            new_username = bot_info.username if bot_info.username != self.config.username else None
            
            await api_client.update_bot_status(
                self.config.id,
                bot_username=new_username
            )

            if new_username:
                self.config.username = new_username

            # Запускаем polling с передачей tenant_id в контекст
            await self.dp.start_polling(
                self.bot,
                tenant_id=self.config.tenant_id,
                tenant_slug=self.config.tenant_slug,
            )
        except Exception as e:
            logger.error(f"❌ Ошибка бота {self.config.tenant_slug}: {e}")
            await api_client.update_bot_status(
                self.config.id,
                error_message=str(e)
            )
            raise
        finally:
            self._running = False
            await self.bot.session.close()

    async def stop(self):
        """Остановка бота"""
        if self._running:
            await self.dp.stop_polling()
            self._running = False


class BotManager:
    """Менеджер для управления несколькими ботами"""

    def __init__(self):
        self.workers: dict[int, BotWorker] = {}  # tenant_id -> BotWorker
        self.tasks: dict[int, asyncio.Task] = {}
        self._active_tokens: dict[str, int] = {}  # token -> tenant_id
        self._refresh_interval = 30  # секунд

    async def load_bots_from_api(self):
        """Загружаем активные боты из API"""
        logger.info("📥 Загружаю список активных ботов...")

        result = await api_client.get_telegram_bots()

        if not result.get("success"):
            logger.error(f"❌ Не удалось загрузить ботов: {result}")
            return

        bots_data = result.get("data", [])
        logger.info(f"📋 Найдено {len(bots_data)} активных ботов")

        for bot_data in bots_data:
            config = BotConfig(
                id=bot_data["id"],
                tenant_id=bot_data["tenant_id"],
                tenant_slug=bot_data["tenant_slug"],
                token=bot_data["token"],
                username=bot_data.get("username"),
            )
            await self.add_worker(config)

    async def add_worker(self, config: BotConfig):
        """Добавить нового бота"""
        if config.tenant_id in self.workers:
            logger.warning(f"⚠️ Бот для tenant {config.tenant_slug} уже запущен")
            return

        # Один токен = один polling, иначе Telegram вернёт ConflictError
        if config.token in self._active_tokens:
            existing_tenant = self._active_tokens[config.token]
            logger.error(
                f"❌ Токен уже используется tenant_id={existing_tenant}, "
                f"пропускаю tenant {config.tenant_slug}"
            )
            await api_client.update_bot_status(
                config.id,
                error_message=f"Токен уже используется другой организацией (tenant_id={existing_tenant})"
            )
            return

        self._active_tokens[config.token] = config.tenant_id
        worker = BotWorker(config)
        self.workers[config.tenant_id] = worker

        # Запускаем в отдельной задаче
        task = asyncio.create_task(
            self._run_worker(config.tenant_id, worker),
            name=f"bot-{config.tenant_slug}"
        )
        self.tasks[config.tenant_id] = task

        logger.info(f"✅ Бот для tenant {config.tenant_slug} добавлен")

    async def _run_worker(self, tenant_id: int, worker: BotWorker):
        """Запуск воркера с обработкой ошибок"""
        try:
            await worker.start()
        except asyncio.CancelledError:
            logger.info(f"🛑 Бот для tenant {worker.config.tenant_slug} остановлен")
        except Exception as e:
            logger.error(f"❌ Бот для tenant {worker.config.tenant_slug} упал: {e}")
        finally:
            # Очищаем после завершения
            token = worker.config.token
            if self._active_tokens.get(token) == tenant_id:
                self._active_tokens.pop(token, None)
            self.workers.pop(tenant_id, None)
            self.tasks.pop(tenant_id, None)

    async def remove_worker(self, tenant_id: int):
        """Остановить бота"""
        if tenant_id not in self.tasks:
            return

        logger.info(f"🛑 Останавливаю бота для tenant_id={tenant_id}")

        # Сначала корректно останавливаем polling
        worker = self.workers.get(tenant_id)
        if worker:
            await worker.stop()

        task = self.tasks[tenant_id]
        task.cancel()

        try:
            await task
        except asyncio.CancelledError:
            pass

    async def refresh_bots(self):
        """Периодическое обновление списка ботов"""
        while True:
            await asyncio.sleep(self._refresh_interval)

            try:
                result = await api_client.get_telegram_bots()
                if not result.get("success"):
                    continue

                active_bots = {b["tenant_id"]: b for b in result.get("data", [])}

                # Добавляем новых
                for tenant_id, bot_data in active_bots.items():
                    if tenant_id not in self.workers:
                        config = BotConfig(
                            id=bot_data["id"],
                            tenant_id=bot_data["tenant_id"],
                            tenant_slug=bot_data["tenant_slug"],
                            token=bot_data["token"],
                            username=bot_data.get("username"),
                        )
                        await self.add_worker(config)

                # Удаляем неактивных
                for tenant_id in list(self.workers.keys()):
                    if tenant_id not in active_bots:
                        await self.remove_worker(tenant_id)

            except Exception as e:
                logger.error(f"❌ Ошибка обновления ботов: {e}")

    async def run(self):
        """Запуск менеджера"""
        logger.info("🚀 Запускаю Bot Manager...")

        # Загружаем начальный список ботов
        await self.load_bots_from_api()

        if not self.workers:
            logger.warning("⚠️ Нет активных ботов для запуска")

        # Запускаем фоновое обновление
        refresh_task = asyncio.create_task(self.refresh_bots())

        try:
            # Ждём завершения всех задач
            while True:
                await asyncio.sleep(1)

                # Проверяем, есть ли живые воркеры
                if self.tasks:
                    done_tasks = [t for t in self.tasks.values() if t.done()]
                    for task in done_tasks:
                        # Проверяем на исключения
                        if task.exception():
                            logger.error(f"Task failed: {task.exception()}")

        except asyncio.CancelledError:
            logger.info("🛑 Останавливаю Bot Manager...")
            refresh_task.cancel()

            # Останавливаем всех ботов
            for tenant_id in list(self.tasks.keys()):
                await self.remove_worker(tenant_id)


# Глобальный экземпляр
bot_manager = BotManager()
