import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from loguru import logger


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
                # Не логируем healthcheck, чтобы не мусорить
                if request.url.path != "/health":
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
