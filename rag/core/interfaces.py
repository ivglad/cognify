from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Iterable, Mapping, MutableMapping, Sequence

from .types import Chunk, DocumentSource, EmbeddedChunk, NormalizedDocument, RetrievalResult


class Converter(ABC):
    """Абстрактный интерфейс для конвертеров документов."""
    
    @abstractmethod
    def convert(self, source: DocumentSource) -> NormalizedDocument:
        """Конвертирует источник документа в нормализованный формат."""
        raise NotImplementedError


class Chunker(ABC):
    """Абстрактный интерфейс для чанкеров документов."""
    
    @abstractmethod
    def build_chunks(self, normalized: NormalizedDocument) -> Sequence[Chunk]:
        """Разбивает нормализованный документ на чанки."""
        raise NotImplementedError


class EmbeddingProvider(ABC):
    """Абстрактный интерфейс для провайдеров эмбеддингов."""
    
    @abstractmethod
    def embed_dense(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт плотные векторные представления для текстов."""
        raise NotImplementedError

    def embed_sparse(self, texts: Sequence[str]) -> Sequence[Mapping[int, float]] | None:
        """Создаёт разреженные векторные представления для текстов."""
        return None

    def embed_query(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для поисковых запросов."""
        return self.embed_dense(texts)

    def embed_document(
        self,
        texts: Sequence[str],
        titles: Sequence[str | None] | None = None,
    ) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для документов."""
        return self.embed_dense(texts)


class VectorDBAdapter(ABC):
    """Абстрактный интерфейс для адаптеров векторных баз данных."""
    
    @abstractmethod
    def upsert(self, embeddings: Iterable[EmbeddedChunk]) -> None:
        """Добавляет или обновляет эмбеддинги в векторной базе данных."""
        raise NotImplementedError

    @abstractmethod
    def hybrid_search(
        self,
        query: str,
        tenant_id: str,
        limit: int,
        plan: MutableMapping[str, Any],
    ) -> Sequence[RetrievalResult]:
        """Выполняет гибридный поиск по векторной базе данных."""
        raise NotImplementedError

    @abstractmethod
    def delete(
        self,
        tenant_id: str,
        document_id: str | list[str] | None = None,
    ) -> None:
        """Удаляет документы или весь тенант из векторной базы данных."""
        raise NotImplementedError


class Normalizer(ABC):
    """Абстрактный интерфейс для нормализаторов текста."""
    
    @abstractmethod
    def normalize_text(self, text: str, language: str | None = None) -> str:
        """Нормализует текст с учётом языка."""
        raise NotImplementedError

    def extract_keywords(self, text: str, language: str | None = None) -> list[str]:
        """Извлекает значимые слова (существительные, глаголы, прилагательные, имена).
        
        По умолчанию возвращает все токены длиной >= 2 символов.
        """
        import re
        return re.findall(r'\b\w{2,}\b', text)

    def lemmatize(self, text: str, language: str | None = None) -> str:
        """Лемматизирует текст (приводит слова к начальной форме).
        
        По умолчанию возвращает текст без изменений.
        """
        return text

    def detect_language(self, text: str) -> str | None:
        """Определяет язык текста.
        
        По умолчанию возвращает None (язык не определён).
        """
        return None


class Reranker(ABC):
    """Абстрактный интерфейс для реранкеров результатов поиска."""
    
    @abstractmethod
    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievalResult],
        limit: int,
    ) -> Sequence[RetrievalResult]:
        """Переранжирует результаты поиска по релевантности запросу."""
        raise NotImplementedError


class LLMProvider(ABC):
    """Абстрактный интерфейс для провайдеров языковых моделей."""
    
    @abstractmethod
    async def complete(self, prompt: str, **options: Any) -> str:
        """Выполняет генерацию текста по промпту."""
        raise NotImplementedError
