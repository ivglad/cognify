"""
MCP (Model Context Protocol) сервис для обработки функций через YandexGPT
"""

import requests
import json
import re
from typing import Optional
from services.api_client import APIClient
from services.mcp_functions import MCP_FUNCTIONS, MCP_CONTEXT

class MCPService:
    def __init__(self):
        self.api_client = APIClient()
        self.base_url = "http://localhost:8001"
        self.functions = MCP_FUNCTIONS
        self.context = MCP_CONTEXT

    def clean_json_response(self, text: str) -> str:
        """Очищает ответ от markdown форматирования и извлекает JSON"""
        # Удаляем обратные кавычки и маркдаун
        cleaned = re.sub(r'^```json\s*|\s*```$', '', text, flags=re.MULTILINE)
        # Удаляем лишние пробелы
        cleaned = cleaned.strip()
        return cleaned

    def _handle_docs(self, telegram_id: str) -> dict:
        """Обработчик функции docs"""
        print("� Выызвана MCP функция: docs")
        return {"action": "docs", "telegram_id": telegram_id}
    
    def _handle_context(self, telegram_id: str) -> None:
        """Обработчик функции context"""
        print("🤖 Вызвана функция: context (RAG)")
        return None

    async def execute_function(self, func_name: str, telegram_id: str) -> dict:
        """Выполняет функцию по имени используя словарь обработчиков"""
        print(f"🔧 Выполняю MCP функцию: {func_name}")
        
        # Словарь обработчиков функций
        handlers = {
            "docs": self._handle_docs,
            "context": self._handle_context,
        }
        
        handler = handlers.get(func_name)
        
        if handler:
            return handler(telegram_id)
        else:
            print(f"❌ MCP функция {func_name} не найдена, используем context")
            return None

    async def process_message(self, telegram_id: str, message: str) -> Optional[dict]:
        """
        Определяет намерение пользователя через YandexGPT:
        - docs: показать список документов
        - context: ответить на вопрос через RAG (возвращает None для fallback)
        """
        try:
            print(f"🔍 Анализирую сообщение через MCP: {message}")
            
            # Отправляем запрос на генерацию в YandexGPT
            response = requests.post(
                f"{self.base_url}/api/yandex/generate",
                json={
                    "message": message,
                    "context": self.context
                },
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            result = response.json()
            
            if not result.get('success'):
                print(f"❌ Ошибка от YandexGPT: {result.get('message')}")
                return None
            
            print(f"✅ YandexGPT ответ получен: {result['data']['response']}")
            
            # Очищаем ответ от markdown форматирования
            cleaned_response = self.clean_json_response(result['data']['response'])
            print(f"🧹 Очищенный ответ: {cleaned_response}")
            
            # Парсим JSON ответ от YandexGPT
            try:
                gpt_response = json.loads(cleaned_response)
                func_name = gpt_response.get('funcName')
                
                if not func_name:
                    print("❌ Не удалось найти funcName в ответе")
                    return None
                
                print(f"🎯 Найдена MCP функция: {func_name}")
                
                # Выполняем функцию
                execution_result = await self.execute_function(func_name, telegram_id)
                
                if execution_result is None:
                    print(f"🔄 Функция {func_name} вернула None, используем fallback")
                    return None
                
                print(f"📝 Результат выполнения MCP: {execution_result}")
                return execution_result
                
            except json.JSONDecodeError as e:
                print(f"❌ Ошибка парсинга JSON ответа: {e}")
                print(f"📄 Сырой ответ: {result['data']['response']}")
                print(f"📄 Очищенный ответ: {cleaned_response}")
                return None
                
        except Exception as e:
            print(f"❌ Ошибка MCP обработки: {e}")
            return None