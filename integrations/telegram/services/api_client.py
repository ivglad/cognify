import httpx
from typing import Any, Optional

from config import settings


class APIClient:
    def __init__(self):
        self.base_url = settings.backend_api_url
        self.telegram_url = f"{self.base_url}/telegram"
        self.chat_url = f"{self.base_url}/chat"
        self.audio_url = f"{self.base_url}/audio"
        self.timeout = 30.0

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health")
                return response.is_success
        except httpx.RequestError:
            return False

    async def get_telegram_bots(self) -> dict[str, Any]:
        """Получить список активных ботов"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(f"{self.telegram_url}/bots/active")
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}

    async def update_bot_status(
        self,
        bot_id: int,
        is_active: Optional[bool] = None,
        bot_username: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> dict[str, Any]:
        """Обновить статус бота"""
        payload = {}
        if is_active is not None:
            payload["is_active"] = is_active
        if bot_username is not None:
            payload["bot_username"] = bot_username
        if error_message is not None:
            payload["error_message"] = error_message

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.patch(
                    f"{self.telegram_url}/bots/{bot_id}/status",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}

    async def register_user(self, telegram_user, tenant_id: Optional[int] = None) -> dict[str, Any]:
        telegram_data = {
            "id": telegram_user.id,
            "is_bot": telegram_user.is_bot,
            "first_name": telegram_user.first_name,
            "last_name": telegram_user.last_name,
            "username": telegram_user.username,
            "language_code": telegram_user.language_code,
        }
        telegram_data = {k: v for k, v in telegram_data.items() if v is not None}

        payload = {"telegram_data": telegram_data}
        if tenant_id:
            payload["tenant_id"] = tenant_id

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.telegram_url}/register",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "message": f"Ошибка соединения: {e}"}

    async def get_user_info(self, telegram_id: str, tenant_id: Optional[int] = None) -> dict[str, Any]:
        try:
            payload = {"telegram_id": telegram_id}
            if tenant_id:
                payload["tenant_id"] = tenant_id

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.telegram_url}/user-info",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            return {"success": False, "message": f"HTTP ошибка: {e.response.status_code}"}
        except httpx.RequestError as e:
            return {"success": False, "message": f"Ошибка соединения: {e}"}


    async def send_message(self, telegram_id: str, message: str, tenant_id: Optional[int] = None) -> dict[str, Any]:
        payload = {"telegram_id": telegram_id, "message": message}
        if tenant_id:
            payload["tenant_id"] = tenant_id

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.chat_url}/send-message",
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}

    async def get_user_documents(self, telegram_id: str, tenant_id: Optional[int] = None) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                params = {"telegram_id": telegram_id}
                if tenant_id:
                    params["tenant_id"] = tenant_id

                response = await client.get(
                    f"{self.telegram_url}/documents",
                    params=params,
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}

    async def store_audio(
        self,
        telegram_id: str,
        audio_path: str,
        duration: int | None = None,
        file_size: int | None = None,
        mime_type: str = "audio/ogg",
        tenant_id: Optional[int] = None,
    ) -> dict[str, Any]:
        payload = {
            "telegram_id": telegram_id,
            "audio_path": audio_path,
            "duration": duration,
            "file_size": file_size,
            "mime_type": mime_type,
        }
        if tenant_id:
            payload["tenant_id"] = tenant_id

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(self.audio_url, json=payload)
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}


api_client = APIClient()
