from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.auth.security import decode_access_token
from app.users.repository import get_user_by_email
from typing import Optional

class AuthenticationMiddleware(BaseHTTPMiddleware):
    """
    Middleware для автоматической проверки JWT токенов.
    Добавляет пользователя в request.state, если токен валиден.
    """
    
    # Маршруты, которые не требуют авторизации
    EXCLUDED_PATHS = [
        "/docs",
        "/redoc",
        "/openapi.json",
        "/auth/login",
        "/auth/register",
        "/health", 
    ]
    
    async def dispatch(self, request: Request, call_next):
        # Пропускаем исключенные пути
        if any(request.url.path.startswith(path) for path in self.EXCLUDED_PATHS):
            request.state.authenticated = False
            request.state.user = None
            return await call_next(request)
        
        # Получаем токен из заголовка
        token = self._extract_token(request)
        
        if token:
            db: Session = SessionLocal()
            try:
                payload = decode_access_token(token)
                if payload:
                    email = payload.get("sub")
                    if email:
                        user = get_user_by_email(db, email)
                        if user:
                            request.state.user = user
                            request.state.authenticated = True
                        else:
                            request.state.authenticated = False
                            request.state.user = None
                    else:
                        request.state.authenticated = False
                        request.state.user = None
                else:
                    request.state.authenticated = False
                    request.state.user = None
            except Exception:
                request.state.authenticated = False
                request.state.user = None
            finally:
                db.close()
        else:
            request.state.authenticated = False
            request.state.user = None
        
        response = await call_next(request)
        return response
    
    def _extract_token(self, request: Request) -> Optional[str]:
        """Извлекает токен из заголовка Authorization"""
        authorization = request.headers.get("Authorization")
        if authorization and authorization.startswith("Bearer "):
            return authorization.split(" ")[1]
        return None

