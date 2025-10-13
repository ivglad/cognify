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
                f"{self.base_url}/register",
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
                f"{self.base_url}/user-info",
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