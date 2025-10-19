from __future__ import annotations

import asyncio
import os
from typing import Any

from yandex_cloud_ml_sdk import YCloudML

from rag.workers.common import LLMProvider

# Допустимые параметры OpenAI Chat Completions
OPENAI_ALLOWED_PARAMS = {
    "temperature",
    "max_tokens",
    "response_format",
    "top_p",
    "frequency_penalty",
    "presence_penalty",
}


class YandexLLMProvider(LLMProvider):
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        """
        Инициализирует провайдера языковой модели Yandex AI.

        :param options: словарь параметров
            - folder_id: идентификатор папки (если не задан, используется переменная окружения)
            - model: имя языковой модели (по умолчанию "yandexgpt")
            - compat: режим совместимости; укажите "openai", чтобы включить OpenAI-совместимый API
            - base_url: базовый URL для OpenAI-совместимых запросов (актуален, если compat="openai")

        :raises ValueError: если не задан идентификатор папки YANDEX_FOLDER_ID или не найден YANDEX_API_KEY
        """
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

        # Ленивые клиенты: создаём только тот, который нужен
        self._sdk: YCloudML | None = None
        self._oai_client = None  # type: ignore[assignment]
        self._oai_base_url = str(opts.pop("base_url", "https://llm.api.cloud.yandex.net/v1"))
        if not self._compat_openai:
            self._sdk = YCloudML(folder_id=self._folder_id, auth=self._api_key)

    async def complete(self, prompt: str, **options: Any) -> str:
        """
        Выполняет завершение текста с использованием выбранного режима совместимости.

        - Если совместимость с OpenAI включена (compat="openai"), запрос отправляется в OpenAI-совместимый эндпоинт.
        - Иначе используется нативный SDK Yandex Cloud ML.

        :param prompt: текст запроса пользователя
        :param options: параметры выполнения, перекрывающие базовую конфигурацию:
            - model: имя модели для запроса (иначе используется значение по умолчанию)
            - прочие параметры передаются дальше в соответствующий клиент
        :return: текст ответа модели или пустая строка, если ответ не получен
        """
        runtime_options: dict[str, Any] = dict(options or {})
        model_name = str(runtime_options.pop("model", self._model_name))
        config: dict[str, Any] = dict(self._base_config)
        config.update(runtime_options)

        if self._compat_openai:
            return await self._complete_openai(prompt, model_name, config)
        return await self._complete_native(prompt, model_name, config)

    async def _complete_openai(self, prompt: str, model_name: str, config: dict[str, Any]) -> str:
        """
        Выполняет завершение текста через OpenAI-совместимый интерфейс Yandex Cloud.

        :param prompt: текст запроса
        :param model_name: имя модели (может быть полным с префиксом gpt:// или кратким)
        :param config: словарь параметров; будут использованы только допустимые для OpenAI Chat Completions
        :return: текст ответа или пустая строка
        """
        if self._oai_client is None:
            # Ленивая зависимость: импортируем только при использовании совместимости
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
        if response and response.choices:
            msg = response.choices[0].message
            if msg and getattr(msg, "content", None):
                return str(msg.content)
        return ""

    async def _complete_native(self, prompt: str, model_name: str, config: dict[str, Any]) -> str:
        """
        Выполняет завершение текста через нативный SDK Yandex Cloud ML.

        :param prompt: текст запроса
        :param model_name: имя модели в Yandex Cloud ML
        :param config: словарь параметров конфигурации модели
        :return: текст ответа или пустая строка
        """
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
