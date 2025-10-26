"""
Клиент для работы с API backend
"""

import os
import requests
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class APIClient:
    def __init__(self):
        self.base_url = os.getenv("EXTERNAL_API_URL")
        self.telegram_url = f"{self.base_url}/telegram"
        self.chat_url = f"http://localhost:8001/api/chat"
        self.timeout = 10

    def register_user(self, telegram_user) -> Dict:
        """
        Регистрация или получение пользователя через Telegram
        """
        # Собираем все данные пользователя из Telegram
        telegram_data = {
            'id': telegram_user.id,
            'is_bot': telegram_user.is_bot,
            'first_name': telegram_user.first_name,
            'last_name': telegram_user.last_name,
            'username': telegram_user.username,
            'language_code': telegram_user.language_code,
            'is_premium': getattr(telegram_user, 'is_premium', None),
            'added_to_attachment_menu': getattr(telegram_user, 'added_to_attachment_menu', None),
            'can_join_groups': getattr(telegram_user, 'can_join_groups', None),
            'can_read_all_group_messages': getattr(telegram_user, 'can_read_all_group_messages', None),
            'supports_inline_queries': getattr(telegram_user, 'supports_inline_queries', None),
        }
        
        # Убираем None значения
        telegram_data = {k: v for k, v in telegram_data.items() if v is not None}
        
        data = {
            'telegram_data': telegram_data
        }

        try:
            response = requests.post(
                f"{self.telegram_url}/register",
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при регистрации пользователя: {e}")
            return {
                'success': False,
                'message': 'Ошибка соединения с сервером'
            }

    def get_user_info(self, telegram_id: str) -> Dict:
        """
        Получение информации о пользователе
        """
        data = {
            'telegram_id': telegram_id
        }

        try:
            response = requests.post(
                f"{self.telegram_url}/user-info",
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении информации о пользователе: {e}")
            return {
                'success': False,
                'message': 'Ошибка соединения с сервером'
            }

    def send_message(self, telegram_id: str, message: str, message_type: str = 'text', metadata: Optional[Dict] = None) -> Dict:
        """
        Отправка сообщения и получение ответа от бота
        """
        data = {
            'telegram_id': telegram_id,
            'message': message,
            'message_type': message_type,
        }
        
        if metadata:
            data['metadata'] = metadata

        try:
            response = requests.post(
                f"{self.chat_url}/send-message",
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()

            print(response.json())

            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при отправке сообщения: {e}")
            return {
                'success': False,
                'error': 'Ошибка соединения с сервером'
            }

    def get_chat_history(self, telegram_id: str, limit: int = 50) -> Dict:
        """
        Получение истории чата пользователя
        """
        params = {
            'telegram_id': telegram_id,
            'limit': limit
        }

        try:
            response = requests.get(
                f"{self.chat_url}/history",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении истории чата: {e}")
            return {
                'success': False,
                'error': 'Ошибка соединения с сервером'
            }

    def get_chat_context(self, telegram_id: str, messages_count: int = 10) -> Dict:
        """
        Получение контекста чата для LLM
        """
        params = {
            'telegram_id': telegram_id,
            'messages_count': messages_count
        }

        try:
            response = requests.get(
                f"{self.chat_url}/context",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении контекста чата: {e}")
            return {
                'success': False,
                'error': 'Ошибка соединения с сервером'
            }

    def clear_chat_history(self, telegram_id: str) -> Dict:
        """
        Очистка истории чата пользователя
        """
        data = {
            'telegram_id': telegram_id
        }

        try:
            response = requests.delete(
                f"{self.chat_url}/history",
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при очистке истории чата: {e}")
            return {
                'success': False,
                'error': 'Ошибка соединения с сервером'
            }

    def get_user_documents(self, telegram_id: str) -> Dict:
        """
        Получение документов пользователя
        """
        params = {
            'telegram_id': telegram_id
        }

        try:
            response = requests.get(
                f"http://localhost:8001/api/documents",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()

            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении документов: {e}")
            return {
                'success': False,
                'error': 'Ошибка соединения с сервером'
            }

    def answer(self, telegram_id: str, query: str, context_limit: int = 5) -> Dict:
        """
        Получение ответа с использованием документов пользователя (RAG)
        """
        data = {
            'telegram_id': telegram_id,
            'query': query,
            'context_limit': context_limit
        }

        try:
            response = requests.post(
                f"{self.chat_url}/answer",
                json=data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении RAG-ответа: {e}")
            return {
                'success': False,
                'error': 'Ошибка соединения с сервером'
            }

    def health_check(self) -> bool:
        """
        Проверка доступности API
        """
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=5
            )
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException:
            return False