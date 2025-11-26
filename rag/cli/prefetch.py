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


def prefetch_bge_m3() -> None:
    """Скачивает модель BGE-M3 в кэш HuggingFace."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    emb = dict(cfg.get("embedding_provider") or {})

    if str(emb.get("name")) != "bge_m3":
        return

    model_id = str(emb.get("model_id", "BAAI/bge-m3"))
    logger.info("Prefetch BGE-M3", model_id=model_id)

    try:
        snapshot_download(repo_id=model_id, local_files_only=False)
    except Exception:
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
        snapshot_download(repo_id=model_id, local_files_only=False)


def prefetch_reranker() -> None:
    """Скачивает модель и токенизатор реранкера BGE ONNX."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    rerank = dict(cfg.get("reranker") or {})

    if str(rerank.get("name") or "") != "bge_onnx":
        return

    repo_id = rerank.get("repo_id")
    if not repo_id:
        return

    model_dir = rerank.get("model_dir")
    model_filename = rerank.get("model_filename", "model.onnx")
    subfolder = rerank.get("subfolder")
    hub_cache = rerank.get("hub_cache_dir")

    tokenizer_dir = rerank.get("tokenizer_dir")
    tokenizer_filename = rerank.get("tokenizer_filename", "tokenizer.json")
    tokenizer_repo_id = rerank.get("tokenizer_repo_id") or repo_id
    tokenizer_subfolder = rerank.get("tokenizer_subfolder") or None

    logger.info("Prefetch реранкера", repo_id=repo_id)

    # Скачиваем модель
    if model_dir:
        model_path = Path(model_dir, model_filename)
    else:
        model_path = Path(model_filename)

    if not model_path.exists():
        model_path.parent.mkdir(parents=True, exist_ok=True)
        downloaded_model = hf_hub_download(
            repo_id=str(repo_id),
            filename=str(model_filename),
            subfolder=subfolder,
            cache_dir=str(hub_cache) if hub_cache else None,
        )
        shutil.copy2(downloaded_model, model_path)

    # Скачиваем токенизатор
    if tokenizer_dir:
        tokenizer_path = Path(tokenizer_dir, tokenizer_filename)
    else:
        tokenizer_path = Path(tokenizer_filename)

    if tokenizer_repo_id and not tokenizer_path.exists():
        tokenizer_path.parent.mkdir(parents=True, exist_ok=True)
        downloaded_tokenizer = hf_hub_download(
            repo_id=str(tokenizer_repo_id),
            filename=str(tokenizer_filename),
            subfolder=tokenizer_subfolder,
            cache_dir=str(hub_cache) if hub_cache else None,
        )
        shutil.copy2(downloaded_tokenizer, tokenizer_path)


def prefetch_tokenizer() -> None:
    """Скачивает токенизатор для Docling chunker."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    chunker = dict(cfg.get("chunker") or {})
    tokenizer = dict(chunker.get("tokenizer") or {})
    model_id = tokenizer.get("model_id")

    if not model_id:
        return

    logger.info("Prefetch токенизатора", model_id=model_id)

    try:
        snapshot_download(repo_id=str(model_id), local_files_only=False)
    except Exception:
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
        snapshot_download(repo_id=str(model_id), local_files_only=False)

    # Прогрев токенизатора (загрузка в память CPU — быстрая операция)
    tok = AutoTokenizer.from_pretrained(str(model_id))
    tok.encode("warmup", add_special_tokens=False)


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

        local_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            downloaded_path = hf_hub_download(
                repo_id=str(entry_repo),
                filename=str(entry_filename),
                local_dir=str(local_path.parent),
            )
        except Exception:
            continue

        downloaded = Path(downloaded_path)
        if downloaded.resolve() != local_path.resolve():
            shutil.move(str(downloaded), str(local_path))


def prefetch_docling_models() -> None:
    """Скачивает базовые модели Docling."""
    artifacts_dir = os.environ.get("DOCLING_ARTIFACTS_PATH")
    if not artifacts_dir:
        return

    logger.info("Prefetch Docling models", path=artifacts_dir)

    out_dir = Path(artifacts_dir).expanduser()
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
