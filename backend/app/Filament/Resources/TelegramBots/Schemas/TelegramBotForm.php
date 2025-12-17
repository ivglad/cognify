<?php

namespace App\Filament\Resources\TelegramBots\Schemas;

use Filament\Forms\Components\Placeholder;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Toggle;
use Filament\Schemas\Schema;

class TelegramBotForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                Placeholder::make('tenant_name')
                    ->label('Организация')
                    ->content(fn ($record) => $record?->tenant?->name ?? '-'),

                TextInput::make('bot_token')
                    ->label('Токен бота')
                    ->password()
                    ->revealable()
                    ->helperText('Получите токен у @BotFather в Telegram')
                    ->maxLength(255),

                TextInput::make('bot_username')
                    ->label('Username бота')
                    ->prefix('@')
                    ->helperText('Например: my_company_bot')
                    ->maxLength(255),

                Toggle::make('is_active')
                    ->label('Активен')
                    ->helperText('Бот будет принимать сообщения только если активен и настроен токен')
                    ->disabled(fn ($record) => !$record?->isConfigured()),

                Placeholder::make('status')
                    ->label('Статус')
                    ->content(function ($record) {
                        if (!$record) {
                            return '-';
                        }

                        if (!$record->isConfigured()) {
                            return '⚠️ Токен не настроен';
                        }

                        if ($record->last_error_at) {
                            return "❌ Ошибка: {$record->last_error_message}";
                        }

                        if ($record->is_active) {
                            return '✅ Активен';
                        }

                        return '⏸️ Остановлен';
                    }),
            ]);
    }
}
