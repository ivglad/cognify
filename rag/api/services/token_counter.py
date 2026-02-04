from __future__ import annotations

from functools import lru_cache
from typing import Any

from loguru import logger
from transformers import AutoTokenizer


class TokenCounter:
    """Сервис подсчёта токенов для управления бюджетом контекста."""

    def __init__(self, model_id: str | None = None) -> None:
        self._tokenizer: Any | None = None
        self._model_id = model_id

        if model_id:
            self._init_tokenizer(model_id)

    def _init_tokenizer(self, model_id: str) -> None:
        try:
            from huggingface_hub import snapshot_download
            model_path = snapshot_download(
                repo_id=model_id,
                local_files_only=True,
                allow_patterns=[
                    "config.json",
                    "tokenizer.json",
                    "tokenizer_config.json",
                    "vocab.txt",
                    "special_tokens_map.json",
                    "*.model",
                ],
            )
            model_id = model_path
        except Exception as e:
            logger.warning(f"TokenCounter: модель не найдена в кэше: {e}")

        tokenizer_kwargs = {"trust_remote_code": True, "local_files_only": True}
        try:
            self._tokenizer = AutoTokenizer.from_pretrained(model_id, **tokenizer_kwargs)
        except Exception:
            tokenizer_kwargs["local_files_only"] = False
            try:
                self._tokenizer = AutoTokenizer.from_pretrained(model_id, **tokenizer_kwargs)
            except Exception as e:
                logger.error(f"TokenCounter: не удалось загрузить токенизатор: {e}")

    def count(self, text: str) -> int:
        if not text:
            return 0

        if self._tokenizer is not None:
            try:
                return len(self._tokenizer.encode(text, add_special_tokens=False))
            except Exception:
                pass

        return len(text) // 4


_token_counter: TokenCounter | None = None


@lru_cache(maxsize=1)
def get_token_counter() -> TokenCounter:
    global _token_counter
    if _token_counter is None:
        from config import get_config
        config = get_config()
        chunker_config = config.get("chunker", {})
        tokenizer_config = chunker_config.get("tokenizer", {})
        model_id = tokenizer_config.get("model_id")
        _token_counter = TokenCounter(model_id=model_id)
    return _token_counter
