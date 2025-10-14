"""
Обработчики аудио сообщений телеграм бота
"""

import os
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from services.speechkit import transcribe_audio_file
from services.api_client import APIClient
from services.mcp_service import MCPService

api_client = APIClient()
mcp_service = MCPService()

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик голосовых сообщений - унифицированная логика с текстовыми"""
    voice = update.message.voice
    if not voice:
        return
        
    try:
        # Показываем статус "печатает" во время обработки
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        # Скачиваем файл
        file_id = voice.file_id
        file = await context.bot.get_file(file_id)
        file_path = f"downloads/{file_id}.ogg"
        os.makedirs("downloads", exist_ok=True)
        await file.download_to_drive(file_path)
        
        # Транскрибируем
        transcript = await transcribe_audio_file(file_path)
        
        # Удаляем временный файл
        try:
            os.remove(file_path)
        except:
            pass
        
        # Обрабатываем транскрипцию как обычное текстовое сообщение
        await process_transcribed_message(update, context, transcript)
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Ошибка при обработке голосового сообщения**: {str(e)}",
            parse_mode='Markdown'
        )

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик аудио файлов - унифицированная логика с текстовыми"""
    audio = update.message.audio
    if not audio:
        return
        
    try:
        # Показываем статус "печатает" во время обработки
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        # Скачиваем файл
        file_id = audio.file_id
        file = await context.bot.get_file(file_id)
        
        # Определяем расширение файла
        file_ext = ".mp3"  # По умолчанию
        if audio.mime_type:
            if "ogg" in audio.mime_type:
                file_ext = ".ogg"
            elif "wav" in audio.mime_type:
                file_ext = ".wav"
            elif "m4a" in audio.mime_type:
                file_ext = ".m4a"
                
        file_path = f"downloads/{file_id}{file_ext}"
        os.makedirs("downloads", exist_ok=True)
        await file.download_to_drive(file_path)
        
        # Транскрибируем
        transcript = await transcribe_audio_file(file_path)
        
        # Удаляем временный файл
        try:
            os.remove(file_path)
        except:
            pass
        
        # Обрабатываем транскрипцию как обычное текстовое сообщение
        await process_transcribed_message(update, context, transcript)
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Ошибка при обработке аудио файла**: {str(e)}",
            parse_mode='Markdown'
        )

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик документов (аудио файлы, отправленные как документы) - унифицированная логика с текстовыми"""
    document = update.message.document
    if not document:
        return
    
    # Проверяем, является ли документ аудио файлом
    audio_mime_types = [
        'audio/mpeg', 'audio/mp3', 'audio/wav', 'audio/ogg', 
        'audio/m4a', 'audio/aac', 'audio/flac'
    ]
    
    if document.mime_type not in audio_mime_types:
        await update.message.reply_text(
            "📄 **Этот файл не является аудио**. Отправьте аудио файл или голосовое сообщение.",
            parse_mode='Markdown'
        )
        return
    
    try:
        # Показываем статус "печатает" во время обработки
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
        
        # Скачиваем файл
        file_id = document.file_id
        file = await context.bot.get_file(file_id)
        
        # Определяем расширение из имени файла или mime type
        file_ext = ".mp3"
        if document.file_name:
            file_ext = os.path.splitext(document.file_name)[1] or file_ext
        elif document.mime_type:
            mime_to_ext = {
                'audio/mpeg': '.mp3',
                'audio/mp3': '.mp3', 
                'audio/wav': '.wav',
                'audio/ogg': '.ogg',
                'audio/m4a': '.m4a',
                'audio/aac': '.aac',
                'audio/flac': '.flac'
            }
            file_ext = mime_to_ext.get(document.mime_type, '.mp3')
                
        file_path = f"downloads/{file_id}{file_ext}"
        os.makedirs("downloads", exist_ok=True)
        await file.download_to_drive(file_path)
        
        # Транскрибируем
        transcript = await transcribe_audio_file(file_path)
        
        # Удаляем временный файл
        try:
            os.remove(file_path)
        except:
            pass
        
        # Обрабатываем транскрипцию как обычное текстовое сообщение
        await process_transcribed_message(update, context, transcript)
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Ошибка при обработке аудио документа**: {str(e)}",
            parse_mode='Markdown'
        )

async def process_transcribed_message(update: Update, context: ContextTypes.DEFAULT_TYPE, transcript: str):
    """
    Обрабатывает транскрибированное сообщение точно так же, как текстовое сообщение:
    сначала через MCP, потом через обычную логику
    """
    user = update.effective_user
    
    # Проверяем доступность API
    if not api_client.health_check():
        await update.message.reply_text(
            "❌ *Сервис временно недоступен*. Попробуйте позже.",
            parse_mode='Markdown'
        )
        return

    # Показываем статус "печатает" во время обработки MCP и API
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    # Сначала пробуем обработать через MCP
    print(f"🔄 Обрабатываю транскрипцию от пользователя {user.id}: {transcript}")
    mcp_result = await mcp_service.process_message(str(user.id), transcript)
    
    if mcp_result is not None:
        # MCP функция выполнена успешно
        print("✅ MCP обработка транскрипции успешна, выполняю действие")
        
        if mcp_result["action"] == "docs":
            # Используем существующую логику из команды /docs
            result = api_client.get_user_documents(mcp_result["telegram_id"])
            
            if not result.get('success'):
                await update.message.reply_text(
                    f"❌ *Ошибка*: {result.get('error', 'Не удалось получить список документов')}",
                    parse_mode='Markdown'
                )
                return
            
            documents = result.get('data', [])
            
            if not documents:
                await update.message.reply_text("📄 *У вас нет доступных документов*.", parse_mode='Markdown')
                return
            
            # Создаем inline кнопки для каждого документа
            keyboard = []
            for doc in documents:
                button_text = f"📄 {doc.get('title', doc.get('name', 'Без названия'))}"
                callback_data = f"doc_{doc['id']}"
                keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                "📚 *Ваши доступные документы*:\n\nВыберите документ для работы:",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return
            
        elif mcp_result["action"] == "simple_response":
            # Простой текстовый ответ
            await update.message.reply_text(mcp_result["message"], parse_mode='Markdown')
            return
    
    # Fallback к обычной логике через API
    print("🔄 MCP не обработал транскрипцию, используем обычную логику")
    
    # Показываем статус "печатает" перед API запросом
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    result = api_client.send_message(str(user.id), transcript)
    
    if not result.get('data', {}).get('success'):
        await update.message.reply_text(
            f"❌ *Ошибка*: {result.get('error', 'Не удалось обработать сообщение')}",
            parse_mode='Markdown'
        )
        return
    
    # Отправляем ответ пользователю
    bot_response = result.get('data', {}).get('bot_response', 'Извините, не смог сформировать ответ.')
    await update.message.reply_text(bot_response, parse_mode='Markdown')