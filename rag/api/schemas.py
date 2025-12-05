from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IngestDocument(BaseModel):
    """Модель для индексации документа в системе."""
    document_id: str = Field(min_length=1)
    tenant_id: str = Field(default="default", min_length=1, json_schema_extra={"example": "default"})
    uri: str = Field(min_length=1)
    content_hash: str = Field(min_length=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentUploadInfo(BaseModel):
    """Информация о загруженном документе."""
    document_id: str
    job_id: str
    tenant_id: str
    content_hash: str
    uri: str


class IngestUploadResponse(BaseModel):
    """Ответ на запрос индексации документов."""
    batch_id: str
    status: str
    documents: List[DocumentUploadInfo]


class SearchRequest(BaseModel):
    """Запрос на поиск документов."""
    tenant_id: str = Field(default="default", min_length=1, json_schema_extra={"example": "default"})
    query: str = Field(min_length=1)
    # Количество результатов, которое нужно вернуть (для /search).
    # Если не указано — используется default_limit из конфигурации (app.yaml → search).
    limit: Optional[int] = Field(default=None, ge=1, le=128, example=20)
    # Количество чанков для контекста (для /answer).
    # Если не указано — используется context_limit из конфигурации (app.yaml → answer).
    context_limit: Optional[int] = Field(default=None, ge=1, le=128, example=5)
    document_ids: List[str] = Field(default_factory=list)


class SearchResultChunk(BaseModel):
    """Чанк документа в результатах поиска."""
    chunk_id: str
    document_id: str
    tenant_id: str
    text: str
    modality: str
    metadata: Dict[str, Any]
    score: float


class SearchResponse(BaseModel):
    """Ответ на поисковый запрос."""
    results: List[SearchResultChunk]
    count: int


class JobStatusResponse(BaseModel):
    """Информация о состоянии задачи."""
    job_id: str
    status: str
    detail: Optional[str] = None


class JobsBatchRequest(BaseModel):
    """Запрос на получение статуса пакета задач."""
    job_ids: List[str]


class JobsBatchResponse(BaseModel):
    """Ответ со статусами пакета задач."""
    statuses: List[JobStatusResponse]


class AnswerRequest(SearchRequest):
    """Запрос на генерацию ответа на основе найденных документов."""
    llm_options: Optional[Dict[str, Any]] = None


class AnswerResponse(BaseModel):
    """Ответ сгенерированный LLM на основе найденных документов."""
    answer: str
    contexts: List[SearchResultChunk]

# Ingest API schemas
class IngestRequest(BaseModel):
    """Запрос на индексацию документа по URI."""
    tenant_id: str = Field(default="default", min_length=1, json_schema_extra={"example": "default"})
    document_id: str = Field(min_length=1)
    uri: str = Field(min_length=1)
    content_hash: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IngestResponse(BaseModel):
    """Ответ на запрос индексации документа."""
    job_id: str
    document_id: str
    status: str


class IngestError(BaseModel):
    """Информация об ошибке индексации документа."""
    document_id: str
    error: str


class IngestBatchRequest(BaseModel):
    """Запрос на пакетную индексацию документов."""
    documents: List[IngestRequest]


class IngestBatchResponse(BaseModel):
    """Ответ на запрос пакетной индексации."""
    documents: List[IngestResponse]
    errors: List[IngestError] = Field(default_factory=list)
