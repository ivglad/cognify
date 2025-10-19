from __future__ import annotations

from contextlib import contextmanager
from time import perf_counter


@contextmanager
def timed(timings: dict[str, float], key: str):
    started_at = perf_counter()
    try:
        yield
    finally:
        timings[key] = perf_counter() - started_at
