import asyncio
import httpx

from config import settings


class SpeechKitService:
    def __init__(self):
        self.base_url = settings.speechkit_api_url
        self.timeout = 30.0

    async def transcribe(self, file_path: str, language: str = "ru-RU") -> str:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                with open(file_path, "rb") as f:
                    files = {"file": f}
                    data = {"language": language}
                    response = await client.post(
                        f"{self.base_url}/transcribe",
                        files=files,
                        data=data,
                    )

                if not response.is_success:
                    return f"Ошибка транскрибации: {response.status_code}"

                result = response.json()
                task_id = result.get("task_id")

                if not task_id:
                    return "Не удалось получить ID задачи"

                # Polling для получения результата
                for _ in range(30):
                    await asyncio.sleep(2)
                    status_response = await client.get(
                        f"{self.base_url}/transcribe/{task_id}"
                    )

                    if status_response.is_success:
                        status_data = status_response.json()
                        status = status_data.get("status")

                        if status == "completed":
                            return status_data.get("result", "Текст не найден")
                        elif status == "failed":
                            return f"Ошибка: {status_data.get('error', 'Неизвестно')}"

                return "Превышено время ожидания транскрибации"

        except Exception as e:
            return f"Ошибка при транскрибации: {e}"


speechkit_service = SpeechKitService()
