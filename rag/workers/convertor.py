from __future__ import annotations

import gc
from typing import Any

from config import get_config
from convert import load_converter
from core.interfaces import Converter
from core.types import DocumentSource, NormalizedDocument


class ConvertorWorker:
    """Воркер для конвертации документов в нормализованный формат.
    
    Конвертер пересоздаётся после каждого документа для освобождения
    GPU-памяти ONNX Runtime, которая не освобождается без уничтожения сессии.
    """
    def __init__(self, config_path: str | None = None) -> None:
        self._config_path = config_path
        self._converter_entry = self._load_converter_entry()
    
    def _load_converter_entry(self) -> Any:
        """Загружает конфигурацию конвертера."""
        config = get_config(self._config_path)
        return config.get("converter", "docling")
    
    def _create_converter(self) -> Converter:
        """Создаёт новый экземпляр конвертера."""
        return load_converter(self._converter_entry)
    
    def _cleanup_memory(self) -> None:
        """Освобождает GPU-память после конвертации."""
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass

    def process(self, source: DocumentSource) -> NormalizedDocument:
        """Конвертирует источник документа в нормализованный формат."""
        # Создаём конвертер для каждого документа
        converter = self._create_converter()
        try:
            return converter.convert(source)
        finally:
            # Уничтожаем конвертер для освобождения ONNX Runtime сессий
            del converter
            self._cleanup_memory()
