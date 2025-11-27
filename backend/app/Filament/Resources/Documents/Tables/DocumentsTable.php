<?php

namespace App\Filament\Resources\Documents\Tables;

use App\Enums\DocumentStatus;
use Filament\Actions\BulkActionGroup;
use Filament\Actions\DeleteBulkAction;
use Filament\Actions\EditAction;
use Filament\Tables\Columns\TextColumn;
use Filament\Tables\Table;

class DocumentsTable
{
    public static function configure(Table $table): Table
    {
        return $table
            ->columns([
                TextColumn::make('name')
                    ->label('Название')
                    ->searchable()
                    ->sortable(),
                TextColumn::make('user.name')
                    ->label('Владелец')
                    ->searchable()
                    ->sortable(),
                TextColumn::make('rag_status')
                    ->label('Статус')
                    ->badge()
                    ->color(fn (DocumentStatus $state): string => match ($state) {
                        DocumentStatus::QUEUED      => 'gray',
                        DocumentStatus::CONVERTED   => 'gray',
                        DocumentStatus::CHUNKED     => 'gray',
                        DocumentStatus::EMBEDDED    => 'gray',
                        DocumentStatus::INDEXED     => 'success',
                        DocumentStatus::ERROR       => 'danger',
                    })
                    ->formatStateUsing(fn (DocumentStatus $state): string => match ($state) {
                        DocumentStatus::QUEUED      => 'Ожидание',
                        DocumentStatus::CONVERTED   => 'Ожидание',
                        DocumentStatus::CHUNKED     => 'Ожидание',
                        DocumentStatus::EMBEDDED    => 'Ожидание',
                        DocumentStatus::INDEXED     => 'Обработан',
                        DocumentStatus::ERROR       => 'Ошибка',
                        default => (string) $state,
                    }),
                TextColumn::make('created_at')
                    ->label('Создан')
                    ->dateTime()
                    ->sortable(),
                TextColumn::make('rag_indexed_at')
                    ->label('Проиндексирован')
                    ->dateTime()
                    ->sortable()
                    ->toggleable(isToggledHiddenByDefault: true),
            ])
            ->filters([
                //
            ])
            ->recordActions([
                EditAction::make(),
            ])
            ->toolbarActions([
                BulkActionGroup::make([
                    DeleteBulkAction::make(),
                ]),
            ]);
    }
}
