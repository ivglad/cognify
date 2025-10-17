from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IngestDocument(BaseModel):
    document_id: str = Field(min_length=1)
    tenant_id: str = Field(min_length=1)
    uri: str = Field(min_length=1)
    content_hash: str = Field(min_length=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DocumentUploadInfo(BaseModel):
    document_id: str
    job_id: str
    tenant_id: str
    content_hash: str
    uri: str


class IngestUploadResponse(BaseModel):
    batch_id: str
    status: str
    documents: List[DocumentUploadInfo]


class DensePlan(BaseModel):
    weight: float = Field(default=1.0, ge=0)
    k: Optional[int] = Field(default=None, ge=1)
    metric: Optional[str] = None
    dtype: Optional[str] = None
    field: Optional[str] = None
    vector: Optional[List[float]] = None


class TextPlan(BaseModel):
    weight: float = Field(default=1.0, ge=0)
    k: Optional[int] = Field(default=None, ge=1)
    field: Optional[str] = None
    options: Optional[Dict[str, Any]] = None
    query: Optional[str] = None


class FusionPlan(BaseModel):
    type: str = Field(default="rrf")
    k: Optional[int] = Field(default=None, ge=1)


class HybridPlan(BaseModel):
    dense: Optional[DensePlan] = None
    text: Optional[TextPlan] = None
    fusion: Optional[FusionPlan] = None
    filters: Optional[Dict[str, Any]] = None


class SearchRequest(BaseModel):
    tenant_id: str = Field(min_length=1)
    query: str = Field(min_length=1)
    limit: Optional[int] = Field(default=None, ge=1)
    language: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None
    plan: Optional[HybridPlan] = None


class SearchResultChunk(BaseModel):
    chunk_id: str
    document_id: str
    tenant_id: str
    text: str
    modality: str
    metadata: Dict[str, Any]
    score: float


class SearchResponse(BaseModel):
    results: List[SearchResultChunk]
    count: int


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    detail: Optional[str] = None


class JobsBatchRequest(BaseModel):
    job_ids: List[str]


class JobsBatchResponse(BaseModel):
    statuses: List[JobStatusResponse]


class AnswerRequest(SearchRequest):
    context_limit: Optional[int] = Field(default=None, ge=1)
    answer_options: Optional[Dict[str, Any]] = None


class AnswerResponse(BaseModel):
    answer: str
    contexts: List[SearchResultChunk]
