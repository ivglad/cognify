"""
Обработчики аудио сообщений телеграм бота
"""

import os
import asyncio
from telegram import Update
from telegram.ext import ContextTypes
from services.speechkit import transcribe_audio_file
from services.api_client import APIClient

api_client = APIClient()

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик голосовых сообщений"""
    voice = update.message.voice
    if not voice:
        return
        
    try:
        # Отправляем сообщение о начале обработки
        processing_msg = await update.message.reply_text(
            "🎤 **Обрабатываю голосовое сообщение**...",
            parse_mode='Markdown'
        )
        
        # Скачиваем файл
        file_id = voice.file_id
        file = await context.bot.get_file(file_id)
        file_path = f"downloads/{file_id}.ogg"
        os.makedirs("downloads", exist_ok=True)
        await file.download_to_drive(file_path)
        
        # Транскрибируем
        transcript = await transcribe_audio_file(file_path)
        
        # Обновляем сообщение с транскрипцией
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=f"🎤 **Распознано**: {transcript}\n\n⏳ Получаю ответ...",
            parse_mode='Markdown'
        )
        
        # Отправляем транскрипцию в API и получаем ответ
        user = update.effective_user
        result = api_client.send_message(str(user.id), transcript, message_type='voice')
        
        if result.get('data', {}).get('success'):
            bot_response = result.get('data', {}).get('bot_response', 'Извините, не смог сформировать ответ.')
            final_message = f"🎤 **Распознано**: {transcript}\n\n🤖 **Ответ**: {bot_response}"
        else:
            final_message = f"🎤 **Распознано**: {transcript}\n\n❌ **Ошибка**: {result.get('error', 'Не удалось получить ответ')}"
        
        # Обновляем сообщение с финальным результатом
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=final_message,
            parse_mode='Markdown'
        )
        
        # Удаляем временный файл
        try:
            os.remove(file_path)
        except:
            pass
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Ошибка при обработке голосового сообщения**: {str(e)}",
            parse_mode='Markdown'
        )

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик аудио файлов"""
    audio = update.message.audio
    if not audio:
        return
        
    try:
        # Отправляем сообщение о начале обработки
        processing_msg = await update.message.reply_text(
            "🎵 **Обрабатываю аудио файл**...",
            parse_mode='Markdown'
        )
        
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
        
        # Обновляем сообщение с транскрипцией
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=f"🎵 **Распознано**: {transcript}\n\n⏳ Получаю ответ...",
            parse_mode='Markdown'
        )
        
        # Отправляем транскрипцию в API и получаем ответ
        user = update.effective_user
        result = api_client.send_message(str(user.id), transcript, message_type='audio')
        
        if result.get('data', {}).get('success'):
            bot_response = result.get('data', {}).get('bot_response', 'Извините, не смог сформировать ответ.')
            final_message = f"🎵 **Распознано**: {transcript}\n\n🤖 **Ответ**: {bot_response}"
        else:
            final_message = f"🎵 **Распознано**: {transcript}\n\n❌ **Ошибка**: {result.get('error', 'Не удалось получить ответ')}"
        
        # Обновляем сообщение с финальным результатом
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=final_message,
            parse_mode='Markdown'
        )
        
        # Удаляем временный файл
        try:
            os.remove(file_path)
        except:
            pass
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Ошибка при обработке аудио файла**: {str(e)}",
            parse_mode='Markdown'
        )

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик документов (аудио файлы, отправленные как документы)"""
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
        # Отправляем сообщение о начале обработки
        processing_msg = await update.message.reply_text(
            "🎵 **Обрабатываю аудио документ**...",
            parse_mode='Markdown'
        )
        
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
        
        # Обновляем сообщение с транскрипцией
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=f"📄 **Распознано**: {transcript}\n\n⏳ Получаю ответ...",
            parse_mode='Markdown'
        )
        
        # Отправляем транскрипцию в API и получаем ответ
        user = update.effective_user
        result = api_client.send_message(str(user.id), transcript, message_type='document')
        
        if result.get('data', {}).get('success'):
            bot_response = result.get('data', {}).get('bot_response', 'Извините, не смог сформировать ответ.')
            final_message = f"📄 **Распознано**: {transcript}\n\n🤖 **Ответ**: {bot_response}"
        else:
            final_message = f"📄 **Распознано**: {transcript}\n\n❌ **Ошибка**: {result.get('error', 'Не удалось получить ответ')}"
        
        # Обновляем сообщение с финальным результатом
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=final_message,
            parse_mode='Markdown'
        )
        
        # Удаляем временный файл
        try:
            os.remove(file_path)
        except:
            pass
            
    except Exception as e:
        await update.message.reply_text(
            f"❌ **Ошибка при обработке аудио документа**: {str(e)}",
            parse_mode='Markdown'
        )