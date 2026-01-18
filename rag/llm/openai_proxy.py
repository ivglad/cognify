from __future__ import annotations

import asyncio
import os
from typing import Any

from core.interfaces import LLMProvider
from loguru import logger

OPENAI_ALLOWED_PARAMS = {
    "temperature",
    "max_tokens",
    "response_format",
    "reasoning_effort",
    "top_p",
    "presence_penalty",
    "frequency_penalty",
}


class OpenAIProxyProvider(LLMProvider):
    """Провайдер LLM для OpenAI-совместимого прокси."""

    def __init__(self, options: dict[str, Any] | None = None) -> None:
        opts: dict[str, Any] = dict(options or {})
        self._base_url = str(opts.pop("base_url", os.getenv("LLM_PROXY_BASE_URL", ""))).strip()
        self._api_key = str(opts.pop("api_key", os.getenv("LLM_PROXY_API_KEY", ""))).strip()
        self._model_name = str(opts.pop("model", "")).strip()
        self._base_config: dict[str, Any] = opts
        self._oai_client: Any | None = None
        self._last_usage: dict[str, int] | None = None

        if not self._base_url:
            raise ValueError("Не задан base_url для LLM прокси")
        if not self._api_key:
            raise ValueError("Не задан ключ доступа LLM прокси")
        if not self._model_name:
            logger.debug("Дефолтная модель для LLM прокси не задана")

    def get_last_usage(self) -> dict[str, int] | None:
        """Возвращает usage последнего запроса (если доступно)."""
        return dict(self._last_usage) if self._last_usage else None

    async def complete(self, prompt: str, **options: Any) -> str:
        """Выполняет запрос к OpenAI-совместимому прокси."""
        if self._oai_client is None:
            import openai  # type: ignore

            self._oai_client = openai.OpenAI(
                api_key=self._api_key,
                base_url=self._base_url,
            )

        runtime_options: dict[str, Any] = dict(options or {})
        model_name = str(runtime_options.pop("model", self._model_name))
        if not model_name:
            raise ValueError("Не задана модель для LLM прокси")
        config: dict[str, Any] = dict(self._base_config)
        config.update(runtime_options)
        params = {k: v for k, v in config.items() if k in OPENAI_ALLOWED_PARAMS}

        def _call():
            return self._oai_client.chat.completions.create(  # type: ignore[union-attr]
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                **params,
            )

        response = await asyncio.to_thread(_call)
        
        # Сохраняем usage из ответа
        self._last_usage = self._extract_usage(response, model_name)
        
        if response and response.choices:
            message = response.choices[0].message
            if message and getattr(message, "content", None):
                return str(message.content)
        return ""

    def _extract_usage(self, response: Any, model_name: str) -> dict[str, int] | None:
        """Извлекает статистику использования токенов из ответа."""
        if not response or not hasattr(response, "usage") or not response.usage:
            return None
        
        usage = response.usage
        result: dict[str, Any] = {"model": model_name}
        
        # Стандартные поля OpenAI API
        if hasattr(usage, "prompt_tokens") and usage.prompt_tokens is not None:
            result["prompt_tokens"] = int(usage.prompt_tokens)
        if hasattr(usage, "completion_tokens") and usage.completion_tokens is not None:
            result["completion_tokens"] = int(usage.completion_tokens)
        if hasattr(usage, "total_tokens") and usage.total_tokens is not None:
            result["total_tokens"] = int(usage.total_tokens)
        
        # Дополнительные поля (reasoning tokens и т.д.)
        if hasattr(usage, "completion_tokens_details") and usage.completion_tokens_details:
            details = usage.completion_tokens_details
            if hasattr(details, "reasoning_tokens") and details.reasoning_tokens is not None:
                result["reasoning_tokens"] = int(details.reasoning_tokens)
        
        return result if len(result) > 1 else None

