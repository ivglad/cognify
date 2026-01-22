"""Клиент для Code Executor Service."""
from __future__ import annotations

import httpx
from loguru import logger
from dataclasses import dataclass


@dataclass
class CodeExecutionResult:
    """Результат выполнения кода."""
    success: bool
    output: str | None = None
    error: str | None = None
    execution_time_ms: int = 0


class CodeExecutorClient:
    """Клиент для взаимодействия с Code Executor Service."""

    def __init__(self, base_url: str = "http://code-executor:8100", timeout: float = 130.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Получает или создаёт HTTP-клиент."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def execute(
        self,
        code: str,
        data_path: str | None = None,
        timeout: int = 120,
    ) -> CodeExecutionResult:
        """
        Выполняет Python-код в sandbox.

        Args:
            code: Python-код для выполнения.
            data_path: Путь к файлу с данными (Arrow/Parquet).
            timeout: Таймаут выполнения в секундах.

        Returns:
            CodeExecutionResult с результатом выполнения.
        """
        client = await self._get_client()
        url = f"{self.base_url}/execute"

        payload = {
            "code": code,
            "timeout": timeout,
        }
        if data_path:
            payload["data_path"] = data_path

        try:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

            return CodeExecutionResult(
                success=data.get("success", False),
                output=data.get("output"),
                error=data.get("error"),
                execution_time_ms=data.get("execution_time_ms", 0),
            )

        except httpx.TimeoutException:
            logger.error(f"Таймаут при выполнении кода в sandbox")
            return CodeExecutionResult(
                success=False,
                error="Таймаут выполнения кода",
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP ошибка code-executor: {e.response.status_code}")
            return CodeExecutionResult(
                success=False,
                error=f"HTTP ошибка: {e.response.status_code}",
            )

        except Exception as e:
            logger.exception(f"Ошибка при вызове code-executor: {e}")
            return CodeExecutionResult(
                success=False,
                error=f"Ошибка: {str(e)[:200]}",
            )

    async def health_check(self) -> bool:
        """Проверяет доступность сервиса."""
        try:
            client = await self._get_client()
            response = await client.get(f"{self.base_url}/health")
            return response.status_code == 200
        except Exception:
            return False

    async def close(self) -> None:
        """Закрывает HTTP-клиент."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None


# Singleton экземпляр
_code_executor_client: CodeExecutorClient | None = None


def get_code_executor_client() -> CodeExecutorClient:
    """Возвращает singleton клиент Code Executor."""
    global _code_executor_client
    if _code_executor_client is None:
        _code_executor_client = CodeExecutorClient()
    return _code_executor_client
