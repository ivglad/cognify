from __future__ import annotations

import gc
import multiprocessing
import queue as queue_module
from typing import Any, Callable

from config import get_config
from convert import load_converter
from core.interfaces import Converter
from core.types import DocumentSource, NormalizedDocument


class ProcessingTimeoutError(Exception):
    """Исключение при превышении времени обработки."""
    pass


def _conversion_task(converter_entry: Any, source: DocumentSource, result_queue: multiprocessing.Queue) -> None:
    """Задача конвертации, выполняемая в отдельном процессе."""
    try:
        converter = load_converter(converter_entry)
        result = converter.convert(source)
        result_queue.put(("success", result))
    except Exception as e:
        result_queue.put(("error", str(e)))
    finally:
        # Явная очистка ресурсов в дочернем процессе
        if 'converter' in locals():
            del converter
        gc.collect()


class ConvertorWorker:
    """Воркер для конвертации документов в нормализованный формат.
    
    Использует multiprocessing для изоляции утечек памяти и жесткого
    прерывания зависших задач (OCR/PDF processing).
    """
    def __init__(self, config_path: str | None = None) -> None:
        self._config_path = config_path
        self._converter_entry = self._load_converter_entry()
    
    def _load_converter_entry(self) -> Any:
        """Загружает конфигурацию конвертера."""
        config = get_config(self._config_path)
        return config.get("converter", "docling")

    def process(
        self,
        source: DocumentSource,
        cancel_check: Callable[[], bool] | None = None,
    ) -> NormalizedDocument:
        """Конвертирует источник документа в нормализованный формат в отдельном процессе."""
        # Получаем таймаут из конфигурации (по умолчанию 600 секунд)
        timeout_seconds = 600
        if isinstance(self._converter_entry, dict):
            timeout_seconds = int(self._converter_entry.get("timeout", 600))

        # Используем spawn для безопасной работы с CUDA/Torch в дочернем процессе
        ctx = multiprocessing.get_context("spawn")
        result_queue = ctx.Queue()
        
        process = ctx.Process(
            target=_conversion_task,
            args=(self._converter_entry, source, result_queue)
        )
        
        process.start()
        try:
            # Важно: ждём результат через очередь, иначе возможен дедлок.
            # Если payload большой, дочерний процесс может заблокироваться на queue.put(...),
            # пока родитель не начнёт читать из очереди.
            timeout_left = float(timeout_seconds)
            poll_seconds = 1.0
            while True:
                try:
                    status, payload = result_queue.get(
                        timeout=min(poll_seconds, timeout_left)
                    )
                    break
                except queue_module.Empty:
                    if cancel_check and cancel_check():
                        if process.is_alive():
                            process.terminate()
                            process.join(timeout=10)
                            if process.is_alive():
                                process.kill()
                                process.join(timeout=10)
                        raise RuntimeError("Задача отменена")
                    timeout_left -= poll_seconds
                    if timeout_left <= 0:
                        raise ProcessingTimeoutError(
                            f"Превышено время обработки документа ({timeout_seconds} c)"
                        )
        finally:
            # Гарантируем освобождение дочернего процесса, даже если он уже завершился.
            process.join(timeout=1)

        if status == "error":
            raise RuntimeError(payload)

        if status != "success":
            raise RuntimeError(f"Неизвестный статус результата конвертации: {status}")
            
        return payload
