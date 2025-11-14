"""
Конфигурация приложения
Аналог Laravel config/
"""

from config.app import app_settings
from config.database import database_settings
from config.filesystems import filesystem_settings
from config.cache import cache_settings
from config.queue import queue_settings
from config.mail import mail_settings

__all__ = [
    "app_settings",
    "database_settings",
    "filesystem_settings",
    "cache_settings",
    "queue_settings",
    "mail_settings",
]
