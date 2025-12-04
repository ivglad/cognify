"""Нормализатор текста на базе spaCy с поддержкой русского и английского языков."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Any, Mapping

from loguru import logger

from core.interfaces import Normalizer


class SpacyNormalizer(Normalizer):
    """Нормализатор на базе spaCy с поддержкой мультиязычности.
    
    Поддерживает русский и английский языки.
    Использует lazy-загрузку моделей для оптимизации памяти.
    """
    
    # Значимые части речи (Universal POS tags)
    # NOUN - существительные, VERB - глаголы, ADJ - прилагательные
    # PROPN - имена собственные, NUM - числительные
    SIGNIFICANT_POS = frozenset({'NOUN', 'VERB', 'ADJ', 'PROPN', 'NUM'})
    
    # Маппинг языков на модели spaCy
    DEFAULT_MODELS: Mapping[str, str] = {
        'ru': 'ru_core_news_md',
        'en': 'en_core_web_md',
    }
    
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        """Инициализация нормализатора.
        
        Args:
            options: Конфигурация нормализатора
                - use_lemmatization: использовать лемматизацию (по умолчанию True)
                - min_token_length: минимальная длина токена (по умолчанию 2)
                - models: маппинг языков на модели spaCy
                - default_language: язык по умолчанию (по умолчанию 'ru')
        """
        opts = dict(options or {})
        self._use_lemma = opts.get('use_lemmatization', True)
        self._min_token_length = opts.get('min_token_length', 2)
        self._default_language = opts.get('default_language', 'ru')
        self._eager_load = opts.get('eager_load', True)
        
        # Пользовательские модели переопределяют дефолтные
        custom_models = opts.get('models', {})
        self._models_config = {**self.DEFAULT_MODELS, **custom_models}
        
        # Кэш загруженных моделей (lazy loading)
        self._loaded_models: dict[str, Any] = {}
        
        # Флаг доступности spaCy
        self._spacy_available: bool | None = None
        
        # Предзагрузка моделей при инициализации если включено
        if self._eager_load:
            self.warmup()

    def warmup(self) -> None:
        """Предзагружает все настроенные модели spaCy.
        
        Вызывается при старте для устранения задержки на первом запросе.
        """
        if not self._is_spacy_available():
            return
        
        logger.info("Предзагрузка моделей spaCy...")
        for lang in self._models_config.keys():
            model = self._get_model(lang)
            if model:
                logger.info(f"  Модель для '{lang}' загружена")

    def _is_spacy_available(self) -> bool:
        """Проверяет доступность spaCy."""
        if self._spacy_available is None:
            try:
                import spacy  # noqa: F401
                self._spacy_available = True
            except ImportError:
                logger.warning("spaCy не установлен, используется fallback-режим")
                self._spacy_available = False
        return self._spacy_available

    def _get_model(self, lang: str):
        """Lazy-загрузка модели spaCy по языку.
        
        Args:
            lang: Код языка ('ru', 'en')
            
        Returns:
            Загруженная модель spaCy или None
        """
        if not self._is_spacy_available():
            return None
        
        # Нормализуем код языка
        lang_key = lang.lower()[:2] if lang else self._default_language
        
        if lang_key in self._loaded_models:
            return self._loaded_models[lang_key]
        
        model_name = self._models_config.get(lang_key)
        if not model_name:
            logger.warning(f"Модель для языка '{lang_key}' не настроена")
            return None
        
        try:
            import spacy
            # Отключаем ненужные компоненты для ускорения
            nlp = spacy.load(model_name, disable=['parser', 'ner'])
            self._loaded_models[lang_key] = nlp
            logger.info(f"Загружена модель spaCy: {model_name}")
            return nlp
        except OSError:
            logger.error(f"Модель spaCy '{model_name}' не найдена. "
                        f"Установите: python -m spacy download {model_name}")
            return None

    def detect_language(self, text: str) -> str | None:
        """Определяет язык текста по символам.
        
        Простая эвристика на основе Unicode-диапазонов.
        """
        if not text:
            return None
        
        # Подсчитываем кириллические и латинские символы
        cyrillic_count = len(re.findall(r'[а-яёА-ЯЁ]', text))
        latin_count = len(re.findall(r'[a-zA-Z]', text))
        
        if cyrillic_count > latin_count:
            return 'ru'
        elif latin_count > 0:
            return 'en'
        
        return self._default_language

    def normalize_text(self, text: str, language: str | None = None) -> str:
        """Нормализует текст: очистка, lowercase, лемматизация.
        
        Args:
            text: Исходный текст
            language: Код языка (опционально, автоопределение)
            
        Returns:
            Нормализованный текст
        """
        if not text:
            return ''
        
        # Базовая очистка
        normalized = text.strip().lower()
        normalized = re.sub(r'[\W_]+', ' ', normalized, flags=re.UNICODE)
        
        # Лемматизация если включена
        if self._use_lemma:
            normalized = self.lemmatize(normalized, language)
        
        return normalized.strip()

    def lemmatize(self, text: str, language: str | None = None) -> str:
        """Лемматизирует текст (приводит слова к начальной форме).
        
        Args:
            text: Исходный текст
            language: Код языка (опционально, автоопределение)
            
        Returns:
            Лемматизированный текст
        """
        lang = language or self.detect_language(text)
        nlp = self._get_model(lang)
        
        if nlp is None:
            return text
        
        doc = nlp(text)
        lemmas = [token.lemma_ for token in doc if token.text.strip()]
        return ' '.join(lemmas)

    def extract_keywords(self, text: str, language: str | None = None) -> list[str]:
        """Извлекает значимые слова с лемматизацией.
        
        Возвращает существительные, глаголы, прилагательные, имена собственные.
        
        Args:
            text: Исходный текст
            language: Код языка (опционально, автоопределение)
            
        Returns:
            Список значимых слов (лемм)
        """
        if not text:
            return []
        
        lang = language or self.detect_language(text)
        nlp = self._get_model(lang)
        
        # Fallback: если spaCy недоступен, возвращаем все токены >= min_length
        if nlp is None:
            return self._fallback_extract_keywords(text)
        
        doc = nlp(text)
        keywords = []
        
        for token in doc:
            # Пропускаем короткие токены и пунктуацию
            if len(token.text) < self._min_token_length:
                continue
            if token.is_punct or token.is_space:
                continue
            
            # Фильтруем по части речи
            if token.pos_ in self.SIGNIFICANT_POS:
                # Используем лемму или оригинал
                word = token.lemma_ if self._use_lemma else token.text
                keywords.append(word)
        
        return keywords

    def _fallback_extract_keywords(self, text: str) -> list[str]:
        """Fallback-метод извлечения ключевых слов без spaCy.
        
        Извлекает все токены длиной >= min_token_length.
        """
        pattern = rf'\b\w{{{self._min_token_length},}}\b'
        return re.findall(pattern, text)

    def get_stopwords(self, language: str | None = None) -> set[str]:
        """Возвращает множество стоп-слов для языка.
        
        Args:
            language: Код языка
            
        Returns:
            Множество стоп-слов
        """
        lang = language or self._default_language
        lang_key = lang.lower()[:2]
        
        if not self._is_spacy_available():
            return set()
        
        try:
            if lang_key == 'ru':
                from spacy.lang.ru.stop_words import STOP_WORDS
            elif lang_key == 'en':
                from spacy.lang.en.stop_words import STOP_WORDS
            else:
                return set()
            return set(STOP_WORDS)
        except ImportError:
            return set()
