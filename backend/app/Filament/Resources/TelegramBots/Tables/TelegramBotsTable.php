<?php

namespace App\Filament\Resources\TelegramBots\Tables;

use Filament\Actions\EditAction;
use Filament\Tables\Columns\IconColumn;
use Filament\Tables\Columns\TextColumn;
use Filament\Tables\Table;

class TelegramBotsTable
{
    public static function configure(Table $table): Table
    {
        return $table
            ->columns([
                TextColumn::make('tenant.name')
                    ->label('Организация')
                    ->searchable()
                    ->sortable()
                    ->visible(fn () => auth()->user()?->is_super_admin),

                TextColumn::make('bot_username')
                    ->label('Username')
                    ->prefix('@')
                    ->placeholder('Не настроен')
                    ->searchable(),

                IconColumn::make('is_configured')
                    ->label('Токен')
                    ->state(fn ($record) => $record->isConfigured())
                    ->boolean()
                    ->trueIcon('heroicon-o-check-circle')
                    ->falseIcon('heroicon-o-x-circle'),

                IconColumn::make('is_active')
                    ->label('Активен')
                    ->boolean(),

                TextColumn::make('last_error_at')
                    ->label('Последняя ошибка')
                    ->dateTime('d.m.Y H:i')
                    ->placeholder('-')
                    ->sortable(),

                TextColumn::make('updated_at')
                    ->label('Обновлён')
                    ->dateTime('d.m.Y H:i')
                    ->sortable(),
            ])
            ->recordActions([
                EditAction::make(),
            ]);
    }
}
