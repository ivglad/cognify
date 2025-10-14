"""
MCP (Model Context Protocol) сервис для обработки функций через YandexGPT
"""

import requests
import json
import re
from typing import Dict, Optional, Any
from services.api_client import APIClient

class MCPService:
    def __init__(self):
        self.api_client = APIClient()
        self.base_url = "http://localhost:8001"
        
        # Словарь доступных функций MCP
        self.functions = {
            "actions": [
                {
                    "funcName": "docs",
                    "desc": "Показать список доступных документов пользователя"
                },
                {
                    "funcName": "print",
                    "desc": "Выводит текст в консоль (для отладки)"
                },
                {
                    "funcName": "len",
                    "desc": "Возвращает длину объекта (строки, списка и т.д.)"
                },
                {
                    "funcName": "str.upper",
                    "desc": "Преобразует строку в верхний регистр"
                },
                {
                    "funcName": "list.append",
                    "desc": "Добавляет элемент в конец списка"
                },
                {
                    "funcName": "dict.get",
                    "desc": "Возвращает значение по ключу из словаря"
                },
                {
                    "funcName": "context",
                    "desc": "Возвращает ответ из RAG системы, если больше ничего не подходит"
                }
            ]
        }
        
        # Контекст для YandexGPT
        self.context = f"{self.functions}\nИспользуй JSON чтобы вернуть только funcName. Определи funcName по запросу из 'desc'. Если запрос не подходит ни под одно описание функции, верни 'context' функцию. Ответ в формате JSON."

    def clean_json_response(self, text: str) -> str:
        """Очищает ответ от markdown форматирования и извлекает JSON"""
        # Удаляем обратные кавычки и маркдаун
        cleaned = re.sub(r'^```json\s*|\s*```$', '', text, flags=re.MULTILINE)
        # Удаляем лишние пробелы
        cleaned = cleaned.strip()
        return cleaned

    async def execute_function(self, func_name: str, telegram_id: str) -> dict:
        """Выполняет функцию по имени и возвращает объект с типом действия"""
        print(f"� Взыполняю MCP функцию: {func_name}")
        
        if func_name == "docs":
            print("📄 Вызвана MCP функция: docs")
            return {"action": "docs", "telegram_id": telegram_id}
        elif func_name == "print":
            print("🖨️ Вызвана функция: print")
            return {"action": "simple_response", "message": "Функция print выполнена (сообщение выведено в консоль)"}
        elif func_name == "len":
            print("📏 Вызвана функция: len")
            return {"action": "simple_response", "message": "Функция len выполнена"}
        elif func_name == "str.upper":
            print("🔠 Вызвана функция: str.upper")
            return {"action": "simple_response", "message": "Функция str.upper выполнена"}
        elif func_name == "list.append":
            print("➕ Вызвана функция: list.append")
            return {"action": "simple_response", "message": "Функция list.append выполнена"}
        elif func_name == "dict.get":
            print("📖 Вызвана функция: dict.get")
            return {"action": "simple_response", "message": "Функция dict.get выполнена"}
        elif func_name == "context":
            print("🤖 Вызвана функция: context (RAG)")
            return None  # Возвращаем None для fallback к обычной логике
        else:
            print(f"❌ MCP функция {func_name} не найдена")
            return None  # Возвращаем None для fallback к обычной логике

    async def process_message(self, telegram_id: str, message: str) -> Optional[dict]:
        """
        Обрабатывает сообщение через MCP:
        1. Отправляет запрос в YandexGPT для определения функции
        2. Если функция найдена - возвращает объект с действием
        3. Если нет - возвращает None для fallback к обычной логике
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