from __future__ import annotations

import os
import time
import json
from pathlib import Path

import docker
from docker.errors import ContainerError, ImageNotFound, APIError
from loguru import logger

from app.config import settings
from app.validator import validate_code, ValidationResult
from app.schemas import ExecuteResponse


class SandboxExecutor:
    """Выполняет Python-код в изолированном Docker-контейнере."""

    def __init__(self) -> None:
        self._client: docker.DockerClient | None = None

    @property
    def client(self) -> docker.DockerClient:
        """Ленивая инициализация Docker-клиента."""
        if self._client is None:
            self._client = docker.from_env()
        return self._client

    def is_docker_available(self) -> bool:
        """Проверяет доступность Docker."""
        try:
            self.client.ping()
            return True
        except Exception as e:
            logger.error(f"Docker недоступен: {e}")
            return False

    def execute(
        self,
        code: str,
        data_path: str | None = None,
        timeout: int | None = None,
    ) -> ExecuteResponse:
        """
        Выполняет код в изолированном sandbox-контейнере.

        Args:
            code: Python-код для выполнения.
            data_path: Путь к файлу с данными (Arrow/Pickle).
            timeout: Таймаут выполнения в секундах.

        Returns:
            ExecuteResponse с результатом выполнения.
        """
        start_time = time.perf_counter()
        timeout = timeout or settings.execution_timeout

        # Валидация кода
        validation: ValidationResult = validate_code(code)
        if not validation.is_valid:
            return ExecuteResponse(
                success=False,
                error=f"Код не прошёл валидацию: {'; '.join(validation.errors)}",
                execution_time_ms=int((time.perf_counter() - start_time) * 1000),
            )

        # Подготовка скрипта с обёрткой
        script = self._prepare_script(code, data_path)

        # Подготовка volumes
        # code-executor работает в Docker и имеет доступ к rag_data volume на /app/data
        # sandbox запускается как sibling container, поэтому монтируем volume напрямую
        volumes: dict[str, dict[str, str]] = {}
        if data_path:
            # Монтируем rag_data volume в sandbox
            volumes[settings.rag_data_volume] = {"bind": "/data", "mode": "ro"}

        container = None
        try:
            container = self.client.containers.run(
                image=settings.sandbox_image,
                command=["-c", script],  # entrypoint уже python
                detach=True,
                # Изоляция
                network_mode="none",
                read_only=True,
                cap_drop=["ALL"],
                security_opt=["no-new-privileges:true"],
                user="1000:1000",
                # Ресурсы
                mem_limit=settings.sandbox_memory_limit,
                cpu_period=100000,
                cpu_quota=settings.sandbox_cpu_quota,
                pids_limit=settings.sandbox_pids_limit,
                # Volumes
                volumes=volumes,
                # Временная директория для записи
                tmpfs={"/tmp": "size=32m,mode=1777"},
            )

            # Ожидание завершения с таймаутом
            result = container.wait(timeout=timeout)
            logs = container.logs().decode("utf-8")
            exit_code = result.get("StatusCode", -1)

            execution_time_ms = int((time.perf_counter() - start_time) * 1000)

            if exit_code == 0:
                return ExecuteResponse(
                    success=True,
                    output=logs.strip(),
                    execution_time_ms=execution_time_ms,
                )
            else:
                return ExecuteResponse(
                    success=False,
                    output=logs.strip() if logs else None,
                    error=f"Код завершился с ошибкой (exit code: {exit_code})",
                    execution_time_ms=execution_time_ms,
                )

        except ImageNotFound:
            logger.error(f"Образ {settings.sandbox_image} не найден")
            return ExecuteResponse(
                success=False,
                error=f"Sandbox образ не найден: {settings.sandbox_image}",
                execution_time_ms=int((time.perf_counter() - start_time) * 1000),
            )

        except ContainerError as e:
            logger.error(f"Ошибка контейнера: {e}")
            return ExecuteResponse(
                success=False,
                error=f"Ошибка выполнения: {e.stderr.decode() if e.stderr else str(e)}",
                execution_time_ms=int((time.perf_counter() - start_time) * 1000),
            )

        except APIError as e:
            # Таймаут или другая ошибка Docker API
            logger.error(f"Docker API ошибка: {e}")
            return ExecuteResponse(
                success=False,
                error=f"Таймаут или ошибка Docker: {str(e)[:200]}",
                execution_time_ms=int((time.perf_counter() - start_time) * 1000),
            )

        except Exception as e:
            logger.exception(f"Неожиданная ошибка при выполнении кода: {e}")
            return ExecuteResponse(
                success=False,
                error=f"Внутренняя ошибка: {str(e)[:200]}",
                execution_time_ms=int((time.perf_counter() - start_time) * 1000),
            )

        finally:
            # Гарантированное удаление контейнера
            if container:
                try:
                    container.remove(force=True)
                except Exception as e:
                    logger.warning(f"Не удалось удалить контейнер: {e}")

    def _prepare_script(self, user_code: str, data_path: str | None) -> str:
        """
        Оборачивает пользовательский код в безопасный шаблон.

        Args:
            user_code: Исходный код пользователя.
            data_path: Путь к файлу с данными (внутри code-executor: /app/data/...).

        Returns:
            Полный скрипт для выполнения.
        """
        # Преобразуем путь /app/data/... в /data/... для sandbox
        container_data_path = None
        if data_path:
            # Путь в code-executor: /app/data/artifacts/tenant/doc/tables/file.arrow
            # Путь в sandbox: /data/artifacts/tenant/doc/tables/file.arrow
            if data_path.startswith("/app/data/"):
                container_data_path = data_path.replace("/app/data/", "/data/", 1)
            else:
                # Fallback: берём только имя файла
                filename = Path(data_path).name
                container_data_path = f"/data/{filename}"

        lines = [
            "# -*- coding: utf-8 -*-",
            "import polars as pl",
            "import numpy as np",
            "import re",
            "from io import StringIO",
            "",
        ]

        # Загрузка данных если указан путь
        if container_data_path:
            if container_data_path.endswith(".arrow"):
                lines.append(f'df = pl.read_ipc("{container_data_path}")')
            elif container_data_path.endswith(".parquet"):
                lines.append(f'df = pl.read_parquet("{container_data_path}")')
            elif container_data_path.endswith(".csv"):
                lines.append(f'df = pl.read_csv("{container_data_path}")')
            else:
                # Попробуем как Arrow по умолчанию
                lines.append(f'df = pl.read_ipc("{container_data_path}")')

            lines.append("")

        # Пользовательский код
        lines.append("# === Пользовательский код ===")
        lines.append(user_code)

        return "\n".join(lines)


# Singleton экземпляр
executor = SandboxExecutor()
