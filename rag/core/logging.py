"""Инфраструктура логирования сервиса RAG на базе Loguru."""

from __future__ import annotations

import logging
import sys
from typing import Iterable

from loguru import logger

from api.deps import get_settings


_COMPACT_TEXT_FORMAT = (
    "<green>{time:HH:mm:ss.SSS}</green> "
    "| <level>{level: <5}</level> "
    "| <level>{message}</level>"
)

_ERROR_TEXT_FORMAT = (
    "<red>{time:YYYY-MM-DD HH:mm:ss.SSS}</red> "
    "| <level>{level: <7}</level> "
    "| <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>\n{exception}"
)


class InterceptHandler(logging.Handler):
    """Перехватывает стандартные логи Python и перенаправляет их в Loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame and frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


class EndpointFilter(logging.Filter):
    """
    Фильтр для исключения логов определенных эндпоинтов.
    
    Используется для подавления шума от healthcheck'ов и метрик.
    """
    
    def __init__(self, ignored_paths: Iterable[str] | None = None) -> None:
        super().__init__()
        self._ignored_paths = set(ignored_paths or [])

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        return not any(path in message for path in self._ignored_paths)


def _clear_handlers(logger_names: Iterable[str]) -> None:
    """Удаляет хендлеры у указанных логгеров и включает propagate."""

    for name in logger_names:
        log = logging.getLogger(name)
        log.handlers = []
        log.propagate = True


def _configure_standard_logging(level: str) -> None:
    """Подключает InterceptHandler к root logger."""

    logging.root.handlers = []
    logging.root.setLevel(level)
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    
    # Фильтруем access logs для uvicorn
    # Исключаем healthchecks и метрики из логов доступа
    logging.getLogger("uvicorn.access").addFilter(
        EndpointFilter(ignored_paths=["/ready", "/health", "/metrics", "/jobs"])
    )


def _add_compact_text_sink(level: str) -> None:
    """Создаёт компактный sink для обычных логов."""

    logger.add(
        sys.stdout,
        level=level,
        format=_COMPACT_TEXT_FORMAT,
        colorize=True,
        backtrace=False,
        diagnose=False,
    )


def _add_error_text_sink() -> None:
    """Добавляет отдельный sink с подробным стеком для ошибок."""

    logger.add(
        sys.stderr,
        level="ERROR",
        format=_ERROR_TEXT_FORMAT,
        colorize=True,
        backtrace=True,
        diagnose=False,
    )


def _configure_loguru(level: str, fmt: str) -> None:
    """Настраивает Loguru для JSON или компактного текстового вывода."""

    logger.remove()
    if fmt == "json":
        logger.add(sys.stdout, level=level, serialize=True, backtrace=True, diagnose=False)
        return

    _add_compact_text_sink(level)
    _add_error_text_sink()


def setup_logging() -> None:
    """Строит единую систему логирования на основе Loguru."""

    settings = get_settings()
    log_level = settings.log_level.upper()
    log_format = settings.log_format.lower()

    loggers_to_intercept = {
        "",
        "uvicorn",
        "uvicorn.error",
        "uvicorn.access",
        "fastapi",
    }
    _clear_handlers(loggers_to_intercept)
    _configure_standard_logging(log_level)
    _configure_loguru(log_level, log_format)
