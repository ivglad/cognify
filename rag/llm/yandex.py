from __future__ import annotations

import asyncio
import os
from typing import Any, Mapping

from yandex_cloud_ml_sdk import YCloudML

from core.interfaces import LLMProvider

OPENAI_ALLOWED_PARAMS = {
    "temperature",
    "max_tokens",
    "response_format",
    "reasoning_effort",
}


class YandexLLMProvider(LLMProvider):
    """Провайдер LLM для Yandex Cloud с поддержкой OpenAI-совместимого API."""
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        opts: dict[str, Any] = dict(options or {})
        folder_id = os.getenv("YANDEX_FOLDER_ID") or str(opts.pop("folder_id", ""))
        api_key = os.getenv("YANDEX_API_KEY")
        if not folder_id:
            raise ValueError("Не задан идентификатор папки YANDEX_FOLDER_ID")
        if not api_key:
            raise ValueError("Не найден YANDEX_API_KEY")
        self._folder_id = folder_id
        self._api_key = api_key
        self._model_name = str(opts.pop("model", "yandexgpt"))
        self._base_config: dict[str, Any] = opts

        compat = str(opts.pop("compat", "")).strip().lower()
        self._compat_openai = compat == "openai"

        self._sdk: YCloudML | None = None
        self._oai_client: Any | None = None
        self._oai_base_url = str(opts.pop("base_url", "https://llm.api.cloud.yandex.net/v1"))
        if not self._compat_openai:
            self._sdk = YCloudML(folder_id=self._folder_id, auth=self._api_key)

        self._last_usage: dict[str, int] | None = None

    def get_last_usage(self) -> dict[str, int] | None:
        """Возвращает usage последнего вызова LLM (если доступно)."""
        return dict(self._last_usage) if self._last_usage else None

    async def complete(self, prompt: str, **options: Any) -> str:
        """Выполняет завершение промпта через Yandex Cloud."""
        runtime_options: dict[str, Any] = dict(options or {})
        model_name = str(runtime_options.pop("model", self._model_name))
        config: dict[str, Any] = dict(self._base_config)
        config.update(runtime_options)

        if self._compat_openai:
            return await self._complete_openai(prompt, model_name, config)
        return await self._complete_native(prompt, model_name, config)

    async def _complete_openai(self, prompt: str, model_name: str, config: dict[str, Any]) -> str:
        """Выполняет запрос через OpenAI-совместимый API."""
        if self._oai_client is None:
            # Ленивая зависимость: OpenAI SDK нужен только при совместимости
            import openai  # type: ignore

            self._oai_client = openai.OpenAI(
                api_key=self._api_key,
                base_url=self._oai_base_url,
                project=self._folder_id,
            )

        model_id = model_name if model_name.startswith("gpt://") else f"gpt://{self._folder_id}/{model_name}"
        params = {k: v for k, v in config.items() if k in OPENAI_ALLOWED_PARAMS}

        def _call():
            return self._oai_client.chat.completions.create(  # type: ignore[union-attr]
                model=model_id,
                messages=[{"role": "user", "content": prompt}],
                **params,
            )

        response = await asyncio.to_thread(_call)
        self._last_usage = self._extract_usage(response)
        if response and response.choices:
            message = response.choices[0].message
            if message and getattr(message, "content", None):
                return str(message.content)
        return ""

    async def _complete_native(self, prompt: str, model_name: str, config: dict[str, Any]) -> str:
        """Выполняет запрос через нативный API Yandex Cloud."""
        self._last_usage = None
        if self._sdk is None:
            self._sdk = YCloudML(folder_id=self._folder_id, auth=self._api_key)
        model = self._sdk.models.completions(model_name)
        configured = model.configure(**config) if config else model
        result = await asyncio.to_thread(configured.run, prompt)
        for alternative in result:
            if hasattr(alternative, "text"):
                return str(alternative.text)
            return str(alternative)
        return ""

    def _extract_usage(self, response: Any) -> dict[str, int] | None:
        """Нормализует usage из OpenAI-совместимого ответа."""
        usage = getattr(response, "usage", None)
        if usage is None:
            return None

        if isinstance(usage, Mapping):
            return {
                'prompt_tokens': int(usage.get('prompt_tokens', 0) or 0),
                'completion_tokens': int(usage.get('completion_tokens', 0) or 0),
                'total_tokens': int(usage.get('total_tokens', 0) or 0),
            }

        dumped = getattr(usage, 'model_dump', None)
        if callable(dumped):
            data = dumped()
            if isinstance(data, Mapping):
                return {
                    'prompt_tokens': int(data.get('prompt_tokens', 0) or 0),
                    'completion_tokens': int(data.get('completion_tokens', 0) or 0),
                    'total_tokens': int(data.get('total_tokens', 0) or 0),
                }

        return {
            'prompt_tokens': int(getattr(usage, 'prompt_tokens', 0) or 0),
            'completion_tokens': int(getattr(usage, 'completion_tokens', 0) or 0),
            'total_tokens': int(getattr(usage, 'total_tokens', 0) or 0),
        }
