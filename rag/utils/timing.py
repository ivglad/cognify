from __future__ import annotations

from contextlib import contextmanager
from time import perf_counter


@contextmanager
def timed(timings: dict[str, float], key: str):
    """Контекстный менеджер для замера времени выполнения."""
    started_at = perf_counter()
    try:
        yield
    finally:
        timings[key] = perf_counter() - started_at
