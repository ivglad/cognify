from __future__ import annotations

from typing import Sequence, Any

from rag.core.interfaces import Reranker
from rag.core.types import RetrievalResult


class PassthroughReranker(Reranker):
    """Реранкер-заглушка, который просто возвращает результаты без изменения порядка."""
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        pass

    def rerank(
        self,
        query: str,
        candidates: Sequence[RetrievalResult],
        limit: int,
    ) -> Sequence[RetrievalResult]:
        """Возвращает первые limit кандидатов без переупорядочивания."""
        return list(candidates)[:limit]
