from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, MutableMapping, Sequence


@dataclass(slots=True)
class DocumentSource:
    document_id: str
    tenant_id: str
    uri: str
    content_hash: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class NormalizedDocument:
    document_id: str
    tenant_id: str
    content: Any
    blocks: Sequence[MutableMapping[str, Any]] | None = None
    assets: Sequence[MutableMapping[str, Any]] = field(default_factory=list)
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Chunk:
    chunk_id: str
    document_id: str
    tenant_id: str
    text: str
    modality: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EmbeddedChunk:
    chunk: Chunk
    vector: Sequence[float]
    sparse_vector: Mapping[int, float] | None = None


@dataclass(slots=True)
class RetrievalResult:
    chunk: Chunk
    score: float
    rerank_score: float | None = None


class Converter(ABC):
    @abstractmethod
    def convert(self, source: DocumentSource) -> NormalizedDocument:
        raise NotImplementedError


class Chunker(ABC):
    @abstractmethod
    def build_chunks(self, normalized: NormalizedDocument) -> Sequence[Chunk]:
        raise NotImplementedError


class EmbeddingProvider(ABC):
    @abstractmethod
    def embed_dense(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        raise NotImplementedError

    def embed_sparse(self, texts: Sequence[str]) -> Sequence[Mapping[int, float]] | None:
        return None

    def embed_query(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        return self.embed_dense(texts)

    def embed_document(
        self,
        texts: Sequence[str],
        titles: Sequence[str | None] | None = None,
    ) -> Sequence[Sequence[float]]:
        return self.embed_dense(texts)


class VectorDBAdapter(ABC):
    @abstractmethod
    def upsert(self, embeddings: Iterable[EmbeddedChunk]) -> None:
        raise NotImplementedError

    @abstractmethod
    def hybrid_search(
        self,
        query: str,
        tenant_id: str,
        limit: int,
        plan: MutableMapping[str, Any],
    ) -> Sequence[RetrievalResult]:
        raise NotImplementedError


class Normalizer(ABC):
    @abstractmethod
    def normalize_text(self, text: str, language: str | None = None) -> str:
        raise NotImplementedError


class Reranker(ABC):
    @abstractmethod
    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievalResult],
        limit: int,
    ) -> Sequence[RetrievalResult]:
        raise NotImplementedError


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, prompt: str, **options: Any) -> str:
        raise NotImplementedError
