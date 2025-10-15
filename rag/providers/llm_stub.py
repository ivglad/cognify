from __future__ import annotations

from rag.workers.common import LLMProvider


class StubLLMProvider(LLMProvider):
    async def complete(self, prompt: str, **options) -> str:
        return "Ответ недоступен: для генерации текста требуется подключение к реальному LLM."
