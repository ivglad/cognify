from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from omegaconf import OmegaConf

DEFAULT_CONFIG_PATH = Path(__file__).with_name("app.yaml")
PROFILE_DIR = Path(__file__).parent / "profiles"


def _load_yaml(path: Path) -> Any:
    """Загружает YAML-файл конфигурации."""
    if not path.exists():
        raise FileNotFoundError(f"Не найден файл конфигурации: {path}")
    return OmegaConf.load(str(path))


def _apply_profile(base_cfg: Any, profile_name: str | None) -> Any:
    """Применяет профиль конфигурации к базовой конфигурации."""
    if not profile_name:
        return base_cfg
    profile_path = PROFILE_DIR / f"{profile_name}.yaml"
    profile_cfg = _load_yaml(profile_path)
    return OmegaConf.merge(base_cfg, profile_cfg)


@lru_cache(maxsize=1)
def get_config(path: str | None = None) -> Mapping[str, Any]:
    """Загружает и возвращает конфигурацию с применением профиля."""
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    base_cfg = _load_yaml(config_path)
    profile_name = os.environ.get("RAG_RUNTIME")
    merged_cfg = _apply_profile(base_cfg, profile_name)
    resolved = OmegaConf.to_container(merged_cfg, resolve=True) or {}
    if not isinstance(resolved, dict):
        raise TypeError("Конфигурация верхнего уровня должна быть mapping")
    return resolved
