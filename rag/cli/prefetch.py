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

from huggingface_hub import hf_hub_download, snapshot_download
from loguru import logger
from transformers import AutoTokenizer

from api.deps import get_app_config
from docling.utils.model_downloader import download_models


def _ensure_model_snapshot(repo_id: str) -> None:
    """
    Гарантирует наличие снапшота модели.
    
    Сначала пытается найти локально (silent mode).
    Если не найдено — скачивает с логированием.
    """
    try:
        snapshot_download(repo_id=repo_id, local_files_only=True)
        logger.info(f"Модель {repo_id} найдена в кэше.")
        return
    except Exception:
        pass  # Не найдено локально

    logger.info(f"Загрузка {repo_id}...")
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
) -> None:
    """
    Гарантирует наличие конкретного файла.
    
    Если файла нет по target_path:
    1. Ищет в кэше HF.
    2. Если нет в кэше — скачивает.
    3. Копирует из кэша в target_path.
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
        logger.info(f"Скачивание файла {filename} из {repo_id}...")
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
    _ensure_model_snapshot(model_id)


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
        logger.info(f"Реранкер {repo_id} найден в кэше.")
        return

    logger.info("Prefetch реранкера", repo_id=repo_id)

    # Обеспечиваем наличие модели
    _ensure_file_download(
        repo_id=repo_id,
        filename=model_filename,
        target_path=model_path,
        subfolder=str(subfolder) if subfolder else None,
        cache_dir=hub_cache,
    )

    # Обеспечиваем наличие токенизатора
    _ensure_file_download(
        repo_id=tokenizer_repo_id,
        filename=tokenizer_filename,
        target_path=tokenizer_path,
        subfolder=str(tokenizer_subfolder) if tokenizer_subfolder else None,
        cache_dir=hub_cache,
    )


def prefetch_tokenizer() -> None:
    """Скачивает токенизатор для Docling chunker."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    chunker = dict(cfg.get("chunker") or {})
    tokenizer = dict(chunker.get("tokenizer") or {})
    model_id = tokenizer.get("model_id")

    if not model_id:
        return

    # Скачиваем/проверяем снапшот
    _ensure_model_snapshot(str(model_id))

    # Прогрев токенизатора (загрузка в память CPU)
    try:
        tok = AutoTokenizer.from_pretrained(str(model_id), local_files_only=True)
        tok.encode("warmup", add_special_tokens=False)
    except Exception as e:
        logger.warning(f"Не удалось прогреть токенизатор {model_id}: {e}")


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

    logger.info("Prefetch RapidOCR", repo_id=repo_id)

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
        )


def prefetch_docling_models() -> None:
    """Скачивает базовые модели Docling."""
    artifacts_dir = os.environ.get("DOCLING_ARTIFACTS_PATH")
    if not artifacts_dir:
        return

    out_dir = Path(artifacts_dir).expanduser()
    
    # Проверяем наличие ключевой модели (layout)
    layout_model = out_dir / "model_artifacts" / "layout" / "config.json"
    if layout_model.exists():
        logger.info("Docling модели найдены в кэше.")
        return

    logger.info("Prefetch Docling models", path=artifacts_dir)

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
        logger.warning("Ошибка prefetch Docling models", error=str(e))


def main() -> None:
    """
    Предзагрузка всех моделей в кэш.
    
    Выполняется при старте контейнера через entrypoint.sh.
    """
    logger.info("Запуск prefetch моделей...")

    tasks_env = (os.environ.get("PREFETCH_TASKS") or "").strip()
    tasks = {t.strip() for t in tasks_env.split(",") if t.strip()} if tasks_env else set()

    prefetch_tasks = {
        "bge_m3": prefetch_bge_m3,
        "reranker": prefetch_reranker,
        "tokenizer": prefetch_tokenizer,
        "rapidocr": prefetch_rapidocr,
        "docling": prefetch_docling_models,
    }

    # Если задачи не заданы — выполняем все
    if not tasks:
        tasks = set(prefetch_tasks.keys())

    for name, func in prefetch_tasks.items():
        if name in tasks:
            try:
                func()
            except Exception as e:
                logger.warning(f"Ошибка prefetch {name}", error=str(e))

    logger.info("Prefetch завершён")


if __name__ == "__main__":
    main()
