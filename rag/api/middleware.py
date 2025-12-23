import os
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from loguru import logger


# Пути healthcheck, которые не логируем как обычные запросы.
_SKIP_LOG_PATHS = {"/health", "/ready"}

# Пути, не требующие аутентификации (healthcheck endpoints)
_PUBLIC_PATHS = {"/health", "/ready", "/docs", "/openapi.json"}


class S2SAuthMiddleware(BaseHTTPMiddleware):
    """Middleware для S2S аутентификации через API key.
    
    Проверяет наличие валидного API key в заголовке X-API-Key.
    Если переменная RAG_API_KEY не установлена, аутентификация отключена.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Пропускаем публичные эндпоинты
        if request.url.path in _PUBLIC_PATHS:
            return await call_next(request)
        
        # Получаем API key из переменной окружения
        expected_key = os.environ.get("RAG_API_KEY", "").strip()
        
        # Если ключ не настроен, пропускаем проверку (для обратной совместимости)
        if not expected_key:
            return await call_next(request)
        
        # Проверяем заголовок X-API-Key
        provided_key = request.headers.get("X-API-Key", "").strip()
        
        if not provided_key:
            logger.warning(
                "S2S auth: отсутствует API key",
                path=request.url.path,
                method=request.method,
            )
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing API key"},
            )
        
        if provided_key != expected_key:
            logger.warning(
                "S2S auth: неверный API key",
                path=request.url.path,
                method=request.method,
            )
            return JSONResponse(
                status_code=403,
                content={"detail": "Invalid API key"},
            )
        
        return await call_next(request)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """
    Middleware для добавления контекста запроса в логи.
    1. Генерирует или извлекает Request ID.
    2. Логирует время выполнения запроса.
    3. Добавляет Request ID в заголовки ответа.
    """

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Получаем ID из заголовка или генерируем новый
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

        # Создаем контекст логгера с привязанным request_id.
        # Все логи внутри этого блока (включая обработчики маршрутов) будут иметь это поле.
        with logger.contextualize(request_id=request_id):
            request_logger = logger.bind(method=request.method, path=request.url.path)
            start_time = time.perf_counter()
            
            # Выполняем запрос
            try:
                response = await call_next(request)
                process_time = time.perf_counter() - start_time
                
                # Логируем успешный запрос (замена access log)
                # Не логируем healthcheck-и, чтобы не мусорить
                if request.url.path not in _SKIP_LOG_PATHS:
                    request_logger.info(
                        "Запрос выполнен",
                        status_code=response.status_code,
                        duration_s=round(process_time, 3),
                    )
                
                response.headers["X-Request-ID"] = request_id
                return response
            except Exception as e:
                # Логируем необработанные ошибки
                process_time = time.perf_counter() - start_time
                request_logger.exception(
                    "Запрос завершился ошибкой",
                    duration_s=round(process_time, 3),
                    error=str(e),
                )
                raise e
