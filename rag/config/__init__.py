from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from omegaconf import OmegaConf

DEFAULT_CONFIG_PATH = Path(__file__).with_suffix(".yaml")


@lru_cache(maxsize=1)
def get_config(path: str | None = None) -> Mapping[str, Any]:
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not config_path.exists():
        raise FileNotFoundError(f"Не найден файл конфигурации: {config_path}")
    cfg = OmegaConf.load(str(config_path))
    resolved = OmegaConf.to_container(cfg, resolve=True) or {}
    if not isinstance(resolved, dict):
        raise TypeError("Конфигурация верхнего уровня должна быть mapping")
    return resolved
