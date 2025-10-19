from __future__ import annotations

from typing import Sequence, Any

from rag.workers.common import Reranker, RetrievalResult


class PassthroughReranker(Reranker):
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        pass
    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievalResult],
        limit: int,
    ) -> Sequence[RetrievalResult]:
        return list(candidates)[:limit]
