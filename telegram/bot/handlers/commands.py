"""
Обработчики команд телеграм бота
"""

import os
import requests
from telegram import Update
from telegram.ext import ContextTypes
from dotenv import load_dotenv

load_dotenv()

EXTERNAL_API_URL = os.getenv("EXTERNAL_API_URL")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if EXTERNAL_API_URL:
        try:
            response = requests.get(EXTERNAL_API_URL, timeout=5)
            response.raise_for_status()
            data = response.json()
            await update.message.reply_text(f"API ответ: {data}")
        except Exception as e:
            print(f"Ошибка при запросе к внешнему API: {e}")