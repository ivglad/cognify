<?php

namespace App\Filament\Resources\ChatHistories\Schemas;

use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Textarea;
use Filament\Schemas\Schema;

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
                    ->columnSpanFull(),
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
