<?php

namespace App\Filament\Resources\ChatHistories\Schemas;

use App\Enums\ChatMessageType;
use Filament\Forms\Components\Placeholder;
use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Textarea;
use Filament\Schemas\Schema;
use Illuminate\Support\HtmlString;

class ChatHistoryForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                Select::make('user_id')
                    ->label('Пользователь')
                    ->relationship('user', 'name')
                    ->required()
                    ->disabled(),
                Textarea::make('user_message')
                    ->label('Сообщение')
                    ->required()
                    ->rows(3)
                    ->disabled()
                    ->columnSpanFull()
                    ->hidden(fn ($record) => $record?->message_type === ChatMessageType::VOICE->value),
                Placeholder::make('audio_player')
                    ->label('Аудио')
                    ->content(function ($record) {
                        if ($record?->message_type !== ChatMessageType::VOICE->value) {
                            return null;
                        }

                        $audioPath = $record->metadata['audio_path'] ?? null;
                        if (!$audioPath) {
                            return 'Аудио файл не найден';
                        }

                        $audioUrl = url("/api/audio/{$audioPath}");
                        $duration = $record->metadata['duration'] ?? 0;
                        $transcription = $record->user_message ?: ($record->metadata['transcription'] ?? '');

                        $transcriptionHtml = $transcription
                            ? "<p class='text-sm mt-2'><strong>Транскрипция:</strong> {$transcription}</p>"
                            : "<p class='text-sm text-gray-400 mt-2'>Транскрипция в обработке...</p>";

                        return new HtmlString("
                            <div class='space-y-2'>
                                <audio controls class='w-full'>
                                    <source src='{$audioUrl}' type='audio/ogg'>
                                    Ваш браузер не поддерживает аудио.
                                </audio>
                                <p class='text-sm text-gray-500'>Длительность: {$duration} сек.</p>
                                {$transcriptionHtml}
                            </div>
                        ");
                    })
                    ->columnSpanFull()
                    ->visible(fn ($record) => $record?->message_type === ChatMessageType::VOICE->value),
                Textarea::make('bot_response')
                    ->label('Ответ')
                    ->required()
                    ->rows(5)
                    ->disabled()
                    ->columnSpanFull(),
                TextInput::make('message_type')
                    ->label('Тип')
                    ->required()
                    ->disabled()
                    ->default('text')
            ]);
    }
}
