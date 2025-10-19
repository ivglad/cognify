from __future__ import annotations

# Мини-прогрев моделей, чтобы исключить холодный старт на первом запросе.
# Логика:
# 1) Эмбеддер (dense + sparse)
# 2) Токенизатор для Docling chunker (если указан в конфиге)

from typing import Any, Mapping

from transformers import AutoTokenizer
from huggingface_hub import snapshot_download

from rag.api.deps import get_embedding_provider, get_app_config


def _warmup_embedder() -> None:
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
    cfg: Mapping[str, Any] = dict(get_app_config())
    emb = dict(cfg.get("embedding_provider") or {})
    model_id = emb.get("model_id")
    if not model_id:
        return
    try:
        snapshot_download(repo_id=str(model_id), local_files_only=False)
    except Exception:
        import os
        os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
        snapshot_download(repo_id=str(model_id), local_files_only=False)


def main() -> None:
    _prefetch_sentence_transformer_repo()
    _warmup_embedder()
    _warmup_docling_tokenizer()


if __name__ == "__main__":
    main()
