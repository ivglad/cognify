from __future__ import annotations

from typing import Any, Iterable, List

from loguru import logger

from core.interfaces import LLMProvider


class LlmRouterProvider(LLMProvider):
    """Маршрутизатор LLM: пробует модели через прокси и падает на дефолтный провайдер.
    
    Порядок приоритетов:
    1. Модели из llm_models (переданные из backend) - высший приоритет
    2. default_provider (Yandex и т.д.) - если llm_models пустой
    3. default_provider - fallback если модели из llm_models недоступны
    """

    def __init__(self, proxy_provider: LLMProvider | None, default_provider: LLMProvider) -> None:
        self._proxy_provider = proxy_provider
        self._default_provider = default_provider
        self._last_usage: dict[str, int] | None = None
        self._last_model_info: dict[str, str] | None = None

    def get_last_usage(self) -> dict[str, int] | None:
        """Возвращает usage последнего запроса (если доступно)."""
        return dict(self._last_usage) if self._last_usage else None

    def get_last_model_info(self) -> dict[str, str] | None:
        """Возвращает информацию о последней использованной модели."""
        return dict(self._last_model_info) if self._last_model_info else None

    async def complete(self, prompt: str, **options: Any) -> str:
        """Выполняет генерацию с fallback на дефолтный провайдер."""
        runtime_options = dict(options or {})
        llm_models = self._extract_models(runtime_options)

        # Пробуем модели через прокси только когда список задан в backend
        if self._proxy_provider and llm_models:
            logger.info("Пробуем LLM модели через прокси", models=llm_models)
            # Есть явный список моделей из backend - пробуем каждую
            for model_name in llm_models:
                result = await self._try_proxy_model(prompt, model_name, runtime_options)
                if result is not None:
                    return result
            # Все модели провалились
            logger.warning("Все LLM модели недоступны, используем fallback", tried_models=llm_models)
        elif not llm_models:
            logger.info("Маршруты LLM не заданы, используем дефолтный провайдер")
        else:
            logger.warning("LLM прокси провайдер не настроен")

        response = await self._default_provider.complete(prompt, **runtime_options)
        usage = self._extract_usage(self._default_provider)
        # Добавляем модель в usage для корректной статистики
        fallback_model = runtime_options.get("model", "gpt-oss-120b")
        if usage is not None:
            usage["model"] = fallback_model
        else:
            usage = {"model": fallback_model}
        self._last_usage = usage
        self._last_model_info = {"provider": "fallback", "model": fallback_model}
        return response

    async def _try_proxy_model(self, prompt: str, model_name: str, options: dict) -> str | None:
        """Пробует выполнить запрос к конкретной модели через прокси."""
        try:
            response = await self._proxy_provider.complete(
                prompt,
                **{**options, "model": model_name},
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "LLM прокси модель недоступна, пробуем следующую",
                model=model_name,
                error=str(exc),
            )
            return None

        if response:
            self._last_usage = self._extract_usage(self._proxy_provider)
            self._last_model_info = {"provider": "llm-proxy", "model": model_name}
            return response

        logger.warning(
            "LLM прокси вернул пустой ответ, пробуем следующую модель",
            model=model_name,
        )
        return None

    @staticmethod
    def _extract_models(options: dict[str, Any]) -> List[str]:
        raw_models = options.pop("llm_models", None)
        if not raw_models:
            return []
        if isinstance(raw_models, str):
            return [raw_models]
        if isinstance(raw_models, Iterable):
            return [str(item) for item in raw_models if str(item).strip()]
        return []

    @staticmethod
    def _extract_usage(provider: LLMProvider) -> dict[str, int] | None:
        get_usage = getattr(provider, "get_last_usage", None)
        if callable(get_usage):
            return get_usage()
        return None

