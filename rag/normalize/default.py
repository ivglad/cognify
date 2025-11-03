from __future__ import annotations

import re
from typing import Any

from snowballstemmer import RussianStemmer, EnglishStemmer

from rag.core.interfaces import Normalizer


class DefaultNormalizer(Normalizer):
    """Нормализатор текста с поддержкой стемминга для русского и английского."""
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        opts = dict(options or {})
        self._lowercase = opts.get("lowercase", True)
        self._remove_punctuation = opts.get("remove_punctuation", True)
        self._stem = opts.get("stem", True)
        self._pattern = re.compile(r"[\W_]+", flags=re.UNICODE)
        self._ru = RussianStemmer()
        self._en = EnglishStemmer()

    def _normalize_basic(self, text: str) -> str:
        """Выполняет базовую нормализацию: обрезка, нижний регистр, удаление пунктуации."""
        normalized = text.strip()
        if self._lowercase:
            normalized = normalized.lower()
        if self._remove_punctuation:
            normalized = self._pattern.sub(" ", normalized)
        return normalized

    def _stem_text(self, tokens: list[str], language: str | None) -> list[str]:
        """Применяет стемминг к токенам в зависимости от языка."""
        if not self._stem:
            return tokens
        if language and language.lower().startswith("ru"):
            return self._ru.stemWords(tokens)
        if language and language.lower().startswith("en"):
            return self._en.stemWords(tokens)
        return tokens

    def normalize_text(self, text: str, language: str | None = None) -> str:
        """Нормализует текст: базовая обработка + стемминг."""
        basic = self._normalize_basic(text)
        tokens = [token for token in basic.split() if token]
        tokens = self._stem_text(tokens, language)
        return " ".join(tokens)
