<?php

namespace App\Filament\Resources\ChatHistories\Tables;

use App\Enums\ChatMessageType;
use Filament\Actions\BulkActionGroup;
use Filament\Actions\DeleteBulkAction;
use Filament\Actions\EditAction;
use Filament\Actions\ViewAction;
use Filament\Tables\Columns\TextColumn;
use Filament\Tables\Filters\SelectFilter;
use Filament\Tables\Filters\Filter;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class ChatHistoriesTable
{
    public static function configure(Table $table): Table
    {
        return $table
            ->columns([
                TextColumn::make('user.name')
                    ->label('Пользователь')
                    ->searchable()
                    ->sortable(),
                TextColumn::make('user_message')
                    ->label('Сообщение пользователя')
                    ->limit(50)
                    ->searchable()
                    ->formatStateUsing(function ($state, $record) {
                        if ($record->message_type === ChatMessageType::VOICE->value) {
                            $duration = $record->metadata['duration'] ?? 0;
                            $transcription = $state ?: ($record->metadata['transcription'] ?? '');
                            if ($transcription) {
                                return "🎤 {$transcription}";
                            }
                            return "🎤 Голосовое ({$duration} сек.)";
                        }
                        return $state;
                    }),
                TextColumn::make('bot_response')
                    ->label('Ответ бота')
                    ->limit(50)
                    ->searchable(),
                TextColumn::make('message_type')
                    ->label('Тип')
                    ->badge()
                    ->formatStateUsing(fn (?string $state): string => match (ChatMessageType::fromString($state)) {
                        ChatMessageType::TEXT  => 'Текст',
                        ChatMessageType::VOICE => 'Голос',
                        ChatMessageType::RAG   => 'База знаний',
                        ChatMessageType::ERROR => 'Ошибка',
                    })
                    ->color(fn (?string $state): string => match (ChatMessageType::fromString($state)) {
                        ChatMessageType::TEXT  => 'success',
                        ChatMessageType::VOICE => 'info',
                        ChatMessageType::RAG   => 'success',
                        ChatMessageType::ERROR => 'danger',
                    }),
                TextColumn::make('created_at')
                    ->label('Дата')
                    ->dateTime('d.m.Y H:i')
                    ->sortable(),
            ])
            ->filters([
                Filter::make('user_id')
                    ->form([
                        \Filament\Forms\Components\Select::make('user_id')
                            ->label('Пользователь')
                            ->relationship('user', 'name')
                            ->searchable()
                            ->preload(),
                    ])
                    ->query(function (Builder $query, array $data): Builder {
                        return $query->when(
                            $data['user_id'],
                            fn (Builder $query, $userId): Builder => $query->where('user_id', $userId),
                        );
                    }),
                SelectFilter::make('message_type')
                    ->label('Тип сообщения')
                    ->options([
                        'text' => 'Текст',
                        'voice' => 'Голос',
                        'rag' => 'RAG',
                    ]),
            ])
            ->defaultSort('created_at', 'desc')
            ->recordActions([
                ViewAction::make(),
            ])
            ->toolbarActions([
                BulkActionGroup::make([
                    DeleteBulkAction::make(),
                ]),
            ]);
    }
}
