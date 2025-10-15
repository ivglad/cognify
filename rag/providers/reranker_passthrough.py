from __future__ import annotations

from typing import Sequence

from rag.workers.common import Reranker, RetrievalResult


class PassthroughReranker(Reranker):
    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievalResult],
        limit: int,
    ) -> Sequence[RetrievalResult]:
        return list(candidates)[:limit]
