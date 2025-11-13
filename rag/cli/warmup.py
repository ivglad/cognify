from __future__ import annotations

# Мини-прогрев моделей, чтобы исключить холодный старт на первом запросе.

import os
import shutil
from pathlib import Path
from typing import Any, Mapping

from transformers import AutoTokenizer
from huggingface_hub import hf_hub_download, snapshot_download

from rag.api.deps import get_embedding_provider, get_app_config
from docling.utils.model_downloader import download_models


def _warmup_embedder() -> None:
    """Прогревает эмбеддер для исключения холодного старта на первом запросе."""
    provider = get_embedding_provider()
    # Прогрев dense
    _ = provider.embed_query(["warmup"])  # type: ignore[arg-type]
    # Прогрев sparse (если включен)
    try:
        _ = getattr(provider, "embed_sparse", None)
        if callable(_):
            provider.embed_sparse(["warmup"])  # type: ignore[attr-defined]
    except Exception:
        # Прогрев sparse не критичен; продолжаем запуск
        pass


def _warmup_docling_tokenizer() -> None:
    """Загружает и прогревает токенизатор для Docling chunker."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    chunker = dict(cfg.get("chunker") or {})
    tokenizer = dict(chunker.get("tokenizer") or {})
    model_id = tokenizer.get("model_id")
    if not model_id:
        return
    # Гарантируем, что репозиторий модели в кэше полностью
    try:
        snapshot_download(repo_id=str(model_id), local_files_only=False)
    except Exception:
        # Возможные проблемы с rust-транспортом (hf_transfer/cas). Пробуем без него.
        import os
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
        snapshot_download(repo_id=str(model_id), local_files_only=False)
    tok = AutoTokenizer.from_pretrained(str(model_id))
    _ = tok.encode("warmup", add_special_tokens=False)


def _prefetch_sentence_transformer_repo() -> None:
    """Предварительно загружает репозиторий Sentence Transformer в кэш."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    emb = dict(cfg.get("embedding_provider") or {})
    if str(emb.get("name") or "") == "tei":
        return
    model_id = emb.get("model_id")
    if not model_id:
        return
    try:
        snapshot_download(repo_id=str(model_id), local_files_only=False)
    except Exception:
        import os
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
        snapshot_download(repo_id=str(model_id), local_files_only=False)


def _prefetch_reranker() -> None:
    """Загружает модель и токенизатор реранкера BGE ONNX в локальный кеш."""
    cfg: Mapping[str, Any] = dict(get_app_config())
    rerank = dict(cfg.get("reranker") or {})
    if str(rerank.get("name") or "") != "bge_onnx":
        return

    repo_id = rerank.get("repo_id")
    model_dir = rerank.get("model_dir")
    model_filename = rerank.get("model_filename", "model.onnx")
    subfolder = rerank.get("subfolder")
    hub_cache = rerank.get("hub_cache_dir")

    tokenizer_dir = rerank.get("tokenizer_dir")
    tokenizer_filename = rerank.get("tokenizer_filename", "tokenizer.json")
    tokenizer_repo_id = rerank.get("tokenizer_repo_id") or repo_id
    tokenizer_subfolder = rerank.get("tokenizer_subfolder") or None

    if not repo_id:
        return

    try:
        from huggingface_hub import hf_hub_download
    except ImportError:
        logger.warning(
            "huggingface_hub отсутствует — пропускаю префетч реранкера"
        )
        return

    if model_dir:
        model_path = Path(model_dir, model_filename)
    else:
        model_path = Path(model_filename)

    # Скачиваем модель, если файл отсутствует в volume
    if not model_path.exists():
        model_path.parent.mkdir(parents=True, exist_ok=True)
        downloaded_model = hf_hub_download(
            repo_id=str(repo_id),
            filename=str(model_filename),
            subfolder=subfolder,
            cache_dir=str(hub_cache) if hub_cache else None,
        )
        shutil.copy2(downloaded_model, model_path)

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


def _prefetch_rapidocr_models() -> None:
    """Загружает модели RapidOCR согласно конфигурации конвертера."""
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

        # Поддержка двух форматов:
        # 1) "filename.ext" — берём общий repo_id
        # 2) {"repo_id": "org/repo", "filename": "path/in/repo.ext"} — переопределяем repo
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
        if downloaded.resolve() == local_path.resolve():
            continue
        shutil.move(str(downloaded), str(local_path))


def _prefetch_docling_core_models() -> None:
    """Идемпотентная загрузка базовых моделей Docling в artifacts_path.
    Требуется, если переменная окружения DOCLING_ARTIFACTS_PATH задана.
    """
    artifacts_dir = os.environ.get("DOCLING_ARTIFACTS_PATH")
    if not artifacts_dir:
        return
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
    except Exception:
        # Не блокируем запуск при сбое загрузки; конвертер повторит позже
        pass


def main() -> None:
    """Основная функция прогрева моделей согласно переменным окружения."""
    mode = (os.environ.get("WARMUP_MODE") or "prefetch").strip().lower()
    tasks_env = (os.environ.get("WARMUP_TASKS") or "").strip()
    tasks = {t.strip() for t in tasks_env.split(",") if t.strip()} if tasks_env else set()

    # Карта доступных задач
    prefetch_tasks = {
        "hf_repo": _prefetch_sentence_transformer_repo,
        "docling_core": _prefetch_docling_core_models,
        "rapidocr": _prefetch_rapidocr_models,
        "reranker": _prefetch_reranker,
    }
    init_tasks = {
        "embedder": _warmup_embedder,
        "tokenizer": _warmup_docling_tokenizer,
    }

    # Если задачи не заданы, используем сохранённое поведение: только префетч всего
    if not tasks:
        for task in ("hf_repo", "docling_core", "rapidocr", "reranker"):
            prefetch_tasks[task]()
        if mode == "full":
            init_tasks["embedder"]()
            init_tasks["tokenizer"]()
        return

    # Выполняем только выбранные задачи
    for name in ("hf_repo", "docling_core", "rapidocr", "reranker"):
        if name in tasks:
            prefetch_tasks[name]()

    if mode == "full":
        for name in ("embedder", "tokenizer"):
            if name in tasks:
                init_tasks[name]()


if __name__ == "__main__":
    main()
