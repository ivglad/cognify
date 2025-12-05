"""
Модуль предзагрузки моделей в кэш.

Скачивает модели с HuggingFace Hub на диск до запуска сервисов.
Выполняется при старте контейнера через entrypoint.sh.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Mapping
import importlib.util
import subprocess
import sys

from huggingface_hub import hf_hub_download, snapshot_download
from loguru import logger
from transformers import AutoTokenizer

from api.deps import get_app_config
from docling.utils.model_downloader import download_models


def _log_prefetch(task: str, action: str, level: str = "info", **kwargs) -> None:
    """Единообразное логирование prefetch-задач."""
    log_fn = getattr(logger, level, logger.info)
    task_label = task
    model_name = kwargs.get("model")
    extras: list[str] = []
    # Для spaCy включаем имя модели в сам task, без лишних суффиксов
    if task == "spacy" and model_name:
        task_label = f"{task} {model_name}"
    else:
        for key in ("model",):
            if key in kwargs and kwargs.get(key) is not None:
                extras.append(f"{key}={kwargs[key]}")
    suffix = f" | {'; '.join(extras)}" if extras else ""
    message = f"Prefetch {task_label}: {action}{suffix}"
    log_fn(message, task=task, **kwargs)


def _ensure_model_snapshot(repo_id: str, task: str) -> None:
    """
    Гарантирует наличие снапшота модели.
    
    Сначала пытается найти локально (silent mode).
    Если не найдено — скачивает с логированием.
    """
    try:
        snapshot_download(repo_id=repo_id, local_files_only=True)
        _log_prefetch(task, "cached", repo_id=repo_id)
        return
    except Exception:
        pass  # Не найдено локально

    _log_prefetch(task, "download", repo_id=repo_id)
    try:
        snapshot_download(repo_id=repo_id, local_files_only=False)
    except Exception:
        # Fallback: отключаем HF transfer при ошибке
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
        snapshot_download(repo_id=repo_id, local_files_only=False)


def _ensure_file_download(
    repo_id: str,
    filename: str,
    target_path: Path,
    subfolder: str | None = None,
    cache_dir: str | None = None,
    task: str | None = None,
) -> None:
    """
    Гарантирует наличие конкретного файла.
    
    Если файла нет по target_path:
    1. Ищет в кэше HF.
    2. Если нет в кэше — скачивает.
    """
    if target_path.exists():
        return

    target_path.parent.mkdir(parents=True, exist_ok=True)
    
    downloaded_path: str | None = None

    # 1. Пробуем найти в кэше HF без сети
    try:
        downloaded_path = hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            subfolder=subfolder,
            cache_dir=cache_dir,
            local_files_only=True
        )
    except Exception:
        pass

    # 2. Если не нашли — скачиваем
    if not downloaded_path:
        try:
            downloaded_path = hf_hub_download(
                repo_id=repo_id,
                filename=filename,
                subfolder=subfolder,
                cache_dir=cache_dir,
                local_files_only=False
            )
        except Exception:
             # Fallback без HF Transfer
             os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
             downloaded_path = hf_hub_download(
                repo_id=repo_id,
                filename=filename,
                subfolder=subfolder,
                cache_dir=cache_dir,
                local_files_only=False
            )
            
    # 3. Копируем
    if downloaded_path:
        shutil.copy2(downloaded_path, target_path)


def prefetch_bge_m3() -> None:
    """Скачивает модель BGE-M3 в кэш HuggingFace."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    emb = dict(cfg.get("embedding_provider") or {})

    if str(emb.get("name")) != "bge_m3":
        return

    model_id = str(emb.get("model_id", "BAAI/bge-m3"))
    _ensure_model_snapshot(model_id, task="bge_m3")
    _log_prefetch("bge_m3", "done", repo_id=model_id)


def _has_spacy_model(model_name: str, models_dir: Path | None) -> bool:
    """Проверяет наличие spaCy-модели по каталогу с meta.json.
    
    Проверяем только целевой volume, чтобы не было ложноположительных результатов.
    """
    if not models_dir:
        return False
    model_path = models_dir / model_name
    meta_path = model_path / "meta.json"
    return meta_path.exists()


def _install_spacy_model(model_name: str, models_dir: Path, model_url: str | None = None) -> None:
    """Ставит spaCy-модель в целевой каталог через pip.
    
    model_url позволяет ставить wheel по прямой ссылке, если пакет недоступен в публичном индексе.
    """
    models_dir.mkdir(parents=True, exist_ok=True)
    target = model_url or model_name
    cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--no-cache-dir",
        "--target",
        str(models_dir),
        target,
    ]
    _log_prefetch(
        "spacy",
        "install",
        model=model_name,
        target=str(models_dir),
        source=target,
    )
    try:
        subprocess.run(cmd, check=True)
        _log_prefetch(
            "spacy",
            "installed",
            model=model_name,
            target=str(models_dir),
            source=target,
        )
    except subprocess.CalledProcessError as e:
        _log_prefetch("spacy", "install error", level="warning", model=model_name, error=str(e))
        raise


def prefetch_spacy_models() -> None:
    """Скачивает модели spaCy в выделенный volume без сети при последующих стартах."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    normalizer = dict(cfg.get("normalizer") or {})
    options = dict(normalizer.get("options") or normalizer)

    models_cfg = dict(options.get("models") or {})
    models_dir_raw = options.get("models_dir") or os.environ.get("SPACY_MODELS_DIR", "/cache/spacy")
    models_dir = Path(models_dir_raw).expanduser()
    models_urls = {
        "ru": os.environ.get("SPACY_MODEL_RU_URL"),
        "en": os.environ.get("SPACY_MODEL_EN_URL"),
    }

    # Дефолтные модели, если в конфиге пусто
    if not models_cfg:
        env_ru = os.environ.get("SPACY_MODEL_RU", "ru_core_news_md")
        env_en = os.environ.get("SPACY_MODEL_EN", "en_core_web_md")
        models_cfg = {"ru": env_ru, "en": env_en}

    if not models_dir:
        _log_prefetch("spacy", "no target dir", level="warning")
        return

    for lang_key, model_name in models_cfg.items():
        if not isinstance(model_name, str) or not model_name.strip():
            continue
        model_name = model_name.strip()
        model_path = models_dir / model_name
        if _has_spacy_model(model_name, models_dir):
            _log_prefetch("spacy", "cached", model=model_name, path=str(model_path), lang=str(lang_key))
            continue
        model_url = models_urls.get(str(lang_key).lower())
        # Если в модели передана прямая ссылка, используем её
        if not model_url and model_name.startswith(("http://", "https://")):
            model_url = model_name
        try:
            _install_spacy_model(model_name, models_dir, model_url=model_url)
        except Exception:
            # Ошибка уже залогирована; продолжаем к следующей модели
            continue
    _log_prefetch("spacy", "done", models_dir=str(models_dir))


def prefetch_reranker() -> None:
    """Скачивает модель и токенизатор реранкера BGE ONNX."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    rerank = dict(cfg.get("reranker") or {})

    if str(rerank.get("name") or "") != "bge_onnx":
        return

    repo_id = str(rerank.get("repo_id"))
    if not repo_id:
        return

    model_dir = rerank.get("model_dir")
    model_filename = str(rerank.get("model_filename", "model.onnx"))
    subfolder = rerank.get("subfolder")
    hub_cache = str(rerank.get("hub_cache_dir")) if rerank.get("hub_cache_dir") else None

    tokenizer_dir = rerank.get("tokenizer_dir")
    tokenizer_filename = str(rerank.get("tokenizer_filename", "tokenizer.json"))
    tokenizer_repo_id = str(rerank.get("tokenizer_repo_id") or repo_id)
    tokenizer_subfolder = rerank.get("tokenizer_subfolder") or None

    # Пути к целевым файлам
    model_path = Path(model_dir, model_filename) if model_dir else Path(model_filename)
    tokenizer_path = Path(tokenizer_dir, tokenizer_filename) if tokenizer_dir else Path(tokenizer_filename)

    if model_path.exists() and tokenizer_path.exists():
        _log_prefetch(
            "reranker",
            "cached",
            repo_id=repo_id,
            model=str(model_path),
            tokenizer=str(tokenizer_path),
        )
        return

    # Обеспечиваем наличие модели
    _ensure_file_download(
        repo_id=repo_id,
        filename=model_filename,
        target_path=model_path,
        subfolder=str(subfolder) if subfolder else None,
        cache_dir=hub_cache,
        task="reranker",
    )

    # Обеспечиваем наличие токенизатора
    _ensure_file_download(
        repo_id=tokenizer_repo_id,
        filename=tokenizer_filename,
        target_path=tokenizer_path,
        subfolder=str(tokenizer_subfolder) if tokenizer_subfolder else None,
        cache_dir=hub_cache,
        task="reranker",
    )
    _log_prefetch("reranker", "done", repo_id=repo_id)


def prefetch_tokenizer() -> None:
    """Скачивает токенизатор для Docling chunker."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    chunker = dict(cfg.get("chunker") or {})
    tokenizer = dict(chunker.get("tokenizer") or {})
    model_id = tokenizer.get("model_id")

    if not model_id:
        return

    # Скачиваем/проверяем снапшот
    _ensure_model_snapshot(str(model_id), task="tokenizer")

    # Прогрев токенизатора (загрузка в память CPU)
    try:
        tok = AutoTokenizer.from_pretrained(str(model_id), local_files_only=True)
        tok.encode("warmup", add_special_tokens=False)
    except Exception as e:
        _log_prefetch("tokenizer", "warmup error", level="warning", model_id=str(model_id), error=str(e))


def prefetch_rapidocr() -> None:
    """Скачивает модели RapidOCR согласно конфигурации."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    converter = dict(cfg.get("converter") or {})

    if str(converter.get("name") or "docling") != "docling":
        return

    ocr = dict(converter.get("ocr") or {})
    if str(ocr.get("engine") or "rapidocr").lower() != "rapidocr":
        return

    download_cfg = dict(ocr.get("download") or {})
    repo_id = download_cfg.get("repo_id")
    repo_files = dict(download_cfg.get("files") or {})

    if not repo_id or not repo_files:
        return

    target_fields = {
        field: ocr.get(field)
        for field in ("det_model_path", "rec_model_path", "rec_keys_path", "cls_model_path")
    }

    for field_name, target in target_fields.items():
        if not target:
            continue
        repo_entry = repo_files.get(field_name)
        if not repo_entry:
            continue

        # Поддержка двух форматов конфигурации
        if isinstance(repo_entry, str):
            entry_repo = repo_id
            entry_filename = repo_entry
        elif isinstance(repo_entry, Mapping):
            entry_repo = str(repo_entry.get("repo_id") or repo_id)
            entry_filename = repo_entry.get("filename")
        else:
            continue

        if not entry_repo or not entry_filename:
            continue

        local_path = Path(str(target)).expanduser()
        if local_path.exists():
            continue

        _ensure_file_download(
            repo_id=str(entry_repo),
            filename=str(entry_filename),
            target_path=local_path,
            # RapidOCR не использует subfolder в явном виде, но если он есть в конфиге - можно передать
            # В текущей реализации subfolder=None, так как он зашит в filename
            task="rapidocr",
        )
    _log_prefetch("rapidocr", "done", repo_id=repo_id)


def prefetch_docling_models() -> None:
    """Скачивает базовые модели Docling."""
    artifacts_dir = os.environ.get("DOCLING_ARTIFACTS_PATH")
    if not artifacts_dir:
        return

    out_dir = Path(artifacts_dir).expanduser()
    
    # Проверяем наличие ключевой модели (layout)
    layout_model = out_dir / "model_artifacts" / "layout" / "config.json"
    if layout_model.exists():
        _log_prefetch("docling", "cached", path=str(out_dir))
        return

    try:
        download_models(
            output_dir=out_dir,
            force=False,
            progress=False,
            with_layout=True,
            with_tableformer=True,
            with_code_formula=True,
            with_picture_classifier=True,
            with_rapidocr=False,
            with_easyocr=False,
        )
    except Exception as e:
        _log_prefetch("docling", "error", level="warning", error=str(e))
        return
    _log_prefetch("docling", "done", path=str(out_dir))


def main() -> None:
    """
    Предзагрузка всех моделей в кэш.
    
    Выполняется при старте контейнера через entrypoint.sh.
    """
    tasks_env = (os.environ.get("PREFETCH_TASKS") or "").strip()
    tasks = {t.strip() for t in tasks_env.split(",") if t.strip()} if tasks_env else set()

    prefetch_tasks = {
        "bge_m3": prefetch_bge_m3,
        "reranker": prefetch_reranker,
        "tokenizer": prefetch_tokenizer,
        "rapidocr": prefetch_rapidocr,
        "docling": prefetch_docling_models,
        "spacy": prefetch_spacy_models,
    }

    # Если задачи не заданы — выполняем все
    if not tasks:
        tasks = set(prefetch_tasks.keys())

    for name, func in prefetch_tasks.items():
        if name in tasks:
            try:
                func()
            except Exception as e:
                _log_prefetch(name, "error", level="warning", error=str(e))

    _log_prefetch("main", "done")


if __name__ == "__main__":
    main()
