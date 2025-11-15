from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.auth.middleware import AuthenticationMiddleware
from app.auth.router import router as auth_router
from app.users.router import router as users_router
from app.chats.router import router as chats_router
from app.documents.router import router as documents_router
from app.permissions.router import router as permissions_router
from config.app import app_settings

app = FastAPI(
    title=app_settings.APP_NAME,
    debug=app_settings.DEBUG,
    version=app_settings.API_VERSION,
)

# Добавляем middleware для авторизации ПЕРЕД CORS
app.add_middleware(AuthenticationMiddleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем роутеры
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(chats_router)
app.include_router(documents_router)
app.include_router(permissions_router)
