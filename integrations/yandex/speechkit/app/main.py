import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.services.yandex_stt import yandex_stt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="SpeechKit Service",
    description="Yandex SpeechKit STT microservice",
    version="0.1.0",
)


class TranscribeRequest(BaseModel):
    file_path: str
    language: str = "ru-RU"


class TranscribeResponse(BaseModel):
    success: bool
    text: str
    error: str | None = None


@app.get("/health")
async def health():
    return {"status": "ok", "service": "speechkit"}


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(request: TranscribeRequest):
    """
    Транскрибирует аудио файл в текст.
    
    file_path — относительный путь к файлу в shared volume (например: "123456/uuid.ogg")
    """
    logger.info(f"Transcribe request: {request.file_path}")

    result = await yandex_stt.transcribe(
        file_path=request.file_path,
        language=request.language,
    )

    if not result["success"]:
        logger.error(f"Transcribe error: {result['error']}")

    return TranscribeResponse(**result)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
