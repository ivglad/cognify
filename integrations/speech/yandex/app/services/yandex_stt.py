import httpx
import logging
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)


class YandexSTTService:
    """Клиент для Yandex SpeechKit Speech-to-Text API (синхронное распознавание)"""

    def __init__(self):
        self.api_url = "https://stt.api.cloud.yandex.net/speech/v1/stt:recognize"
        self.api_key = settings.yandex_api_key
        self.folder_id = settings.yandex_folder_id
        self.timeout = 60.0

    async def transcribe(
        self,
        file_path: str,
        language: str = "ru-RU",
    ) -> dict:
        """
        Транскрибирует аудио файл в текст.
        
        Args:
            file_path: Относительный путь к аудио файлу
            language: Язык распознавания (ru-RU, en-US, etc.)
            
        Returns:
            dict с результатом: {"success": bool, "text": str, "error": str|None}
        """
        # Per-tenant структура: file_path = {tenant_id}/audio/{telegram_id}/{filename}
        full_path = Path(settings.tenants_dir) / file_path

        if not full_path.exists():
            return {
                "success": False,
                "text": "",
                "error": f"Файл не найден: {file_path}",
            }

        try:
            with open(full_path, "rb") as audio_file:
                audio_data = audio_file.read()

            logger.info(f"Transcribing file: {file_path}, size: {len(audio_data)} bytes")

            headers = {
                "Authorization": f"Api-Key {self.api_key}",
                "Content-Type": "audio/ogg",
            }

            params = {
                "folderId": self.folder_id,
                "lang": language,
            }

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    params=params,
                    content=audio_data,
                )

                logger.info(f"Yandex API response: {response.status_code}")

                if response.status_code == 200:
                    result = response.json()
                    text = result.get("result", "")
                    logger.info(f"Transcription result: {text[:100]}...")
                    return {
                        "success": True,
                        "text": text,
                        "error": None,
                    }
                else:
                    error_text = response.text
                    logger.error(f"Yandex API error: {response.status_code} - {error_text}")
                    return {
                        "success": False,
                        "text": "",
                        "error": f"Yandex API error {response.status_code}: {error_text}",
                    }

        except httpx.TimeoutException:
            logger.error("Yandex API timeout")
            return {
                "success": False,
                "text": "",
                "error": "Превышено время ожидания ответа от Yandex API",
            }
        except Exception as e:
            logger.exception(f"Transcription error: {e}")
            return {
                "success": False,
                "text": "",
                "error": f"Ошибка транскрибации: {str(e)}",
            }


yandex_stt = YandexSTTService()
