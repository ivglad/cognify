from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, MutableMapping, Sequence


@dataclass(slots=True)
class DocumentSource:
    """Источник документа с базовыми метаданными."""
    document_id: str
    tenant_id: str
    uri: str
    content_hash: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class NormalizedDocument:
    """Нормализованный документ после конвертации."""
    document_id: str
    tenant_id: str
    content: Any
    blocks: Sequence[MutableMapping[str, Any]] | None = None
    assets: Sequence[MutableMapping[str, Any]] = field(default_factory=list)
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Chunk:
    """Чанк документа с текстом и метаданными."""
    chunk_id: str
    document_id: str
    tenant_id: str
    text: str
    modality: str
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EmbeddedChunk:
    """Чанк с векторными представлениями."""
    chunk: Chunk
    vector: Sequence[float]
    sparse_vector: Mapping[int, float] | None = None


@dataclass(slots=True)
class RetrievalResult:
    """Результат поиска с оценкой релевантности."""
    chunk: Chunk
    score: float
    rerank_score: float | None = None
