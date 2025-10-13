"""
Сервис для работы с SpeechKit API
"""

import os
import requests
import asyncio
from dotenv import load_dotenv

load_dotenv()

SPEECHKIT_API_URL = os.getenv("SPEECHKIT_API_URL", "http://localhost:8002/api/v1")

async def transcribe_audio_file(file_path: str, language: str = "ru-RU") -> str:
    """
    Отправляет аудио файл на транскрибацию в SpeechKit сервис
    
    Args:
        file_path: Путь к аудио файлу
        language: Язык аудио (по умолчанию русский)
        
    Returns:
        Транскрибированный текст или сообщение об ошибке
    """
    try:
        # Отправляем файл на транскрибацию
        with open(file_path, 'rb') as audio_file:
            files = {'file': audio_file}
            data = {'language': language}
            
            response = requests.post(
                f"{SPEECHKIT_API_URL}/transcribe",
                files=files,
                data=data,
                timeout=30
            )
            
        if not response.ok:
            return f"Ошибка при отправке на транскрибацию: {response.status_code}"
            
        result = response.json()
        task_id = result.get('task_id')
        
        if not task_id:
            return "Не удалось получить ID задачи"
            
        # Ждем завершения транскрибации
        max_attempts = 30  # 30 попыток по 2 секунды = 1 минута
        for attempt in range(max_attempts):
            await asyncio.sleep(2)
            
            status_response = requests.get(
                f"{SPEECHKIT_API_URL}/transcribe/{task_id}",
                timeout=10
            )
            
            if status_response.ok:
                status_data = status_response.json()
                status = status_data.get('status')
                
                if status == 'completed':
                    return status_data.get('result', 'Транскрибация завершена, но текст не найден')
                elif status == 'failed':
                    error = status_data.get('error', 'Неизвестная ошибка')
                    return f"Ошибка транскрибации: {error}"
                # Если статус pending или processing, продолжаем ждать
                
        return "Превышено время ожидания транскрибации"
        
    except Exception as e:
        return f"Ошибка при транскрибации: {str(e)}"

def check_speechkit_health() -> bool:
    """
    Проверяет доступность SpeechKit API
    
    Returns:
        True если API доступен, False иначе
    """
    try:
        health_url = SPEECHKIT_API_URL.replace('/api/v1', '/health')
        response = requests.get(health_url, timeout=5)
        return response.ok
    except:
        return False