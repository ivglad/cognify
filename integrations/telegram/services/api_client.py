import httpx
from typing import Any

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

    async def register_user(self, telegram_user) -> dict[str, Any]:
        telegram_data = {
            "id": telegram_user.id,
            "is_bot": telegram_user.is_bot,
            "first_name": telegram_user.first_name,
            "last_name": telegram_user.last_name,
            "username": telegram_user.username,
            "language_code": telegram_user.language_code,
        }
        telegram_data = {k: v for k, v in telegram_data.items() if v is not None}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.telegram_url}/register",
                    json={"telegram_data": telegram_data},
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "message": f"Ошибка соединения: {e}"}

    async def get_user_info(self, telegram_id: str) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.telegram_url}/user-info",
                    json={"telegram_id": telegram_id},
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "message": f"Ошибка соединения: {e}"}


    async def send_message(self, telegram_id: str, message: str) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.chat_url}/send-message",
                    json={"telegram_id": telegram_id, "message": message},
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}

    async def get_user_documents(self, telegram_id: str) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/documents",
                    params={"telegram_id": telegram_id},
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
    ) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.audio_url,
                    json={
                        "telegram_id": telegram_id,
                        "audio_path": audio_path,
                        "duration": duration,
                        "file_size": file_size,
                        "mime_type": mime_type,
                    },
                )
                response.raise_for_status()
                return response.json()
        except httpx.RequestError as e:
            return {"success": False, "error": f"Ошибка соединения: {e}"}


api_client = APIClient()
