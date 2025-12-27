"""Утилиты управления GPU-памятью.

Модуль предоставляет функции для очистки кэша CUDA-памяти,
что позволяет освободить неиспользуемую память после завершения
интенсивных GPU-операций (OCR, конвертация PDF).
"""
import gc
from loguru import logger


def clear_cuda_cache() -> None:
    """Освобождает неиспользуемый кэш GPU-памяти.
    
    PyTorch использует кэширующий аллокатор, который удерживает
    освобождённую память для повторного использования. Эта функция
    принудительно возвращает кэшированную память системе.
    
    Рекомендуется вызывать при отсутствии pending-задач в очереди,
    а не после каждого документа, чтобы избежать overhead.
    """
    # Сначала запускаем Python GC для освобождения ссылок на тензоры
    gc.collect()
    
    try:
        import torch
        if not torch.cuda.is_available():
            return
            
        # Замеряем memory до очистки
        before = torch.cuda.memory_reserved() / 1e9
        
        # Освобождаем неиспользуемый кэш
        torch.cuda.empty_cache()
        
        # Замеряем после очистки
        after = torch.cuda.memory_reserved() / 1e9
        freed = before - after
        
        # Логируем только если освободилось значительное количество памяти (> 100MB)
        if freed > 0.1:
            logger.info(
                "GPU кэш очищен: {before:.2f}GB → {after:.2f}GB (освобождено {freed:.2f}GB)",
                before=before,
                after=after,
                freed=freed,
            )
    except ImportError:
        # PyTorch не установлен — игнорируем
        pass
    except Exception as e:
        # Логируем ошибку, но не прерываем работу
        logger.warning("Не удалось очистить GPU кэш: {error}", error=str(e))
