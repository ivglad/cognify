<?php

namespace App\Filament\Resources\LlmRoutingProfiles\Tables;

use App\Models\AiUsageEvent;
use App\Models\LlmRoutingProfile;
use Filament\Actions\BulkActionGroup;
use Filament\Actions\DeleteAction;
use Filament\Actions\DeleteBulkAction;
use Filament\Actions\EditAction;
use Filament\Tables\Columns\TextColumn;
use Filament\Tables\Columns\ToggleColumn;
use Filament\Tables\Table;

class LlmRoutingProfilesTable
{
    public static function configure(Table $table): Table
    {
        return $table
            ->defaultSort('priority')
            ->columns([
                TextColumn::make('model_name')
                    ->label('Модель')
                    ->searchable()
                    ->sortable(),
                TextColumn::make('proxyModel.metadata.owned_by')
                    ->label('Провайдер')
                    ->getStateUsing(fn ($record) => $record->is_system
                        ? LlmRoutingProfile::PROVIDER_YANDEX
                        : (data_get($record->proxyModel, 'metadata.owned_by') ?: '-')
                    )
                    ->sortable(),
                TextColumn::make('proxyModel.status')
                    ->label('Статус')
                    ->badge()
                    ->getStateUsing(fn ($record) => $record->is_system
                        ? 'available'
                        : ($record->proxyModel->status ?? null)
                    )
                    ->formatStateUsing(fn (?string $state): string => match ($state) {
                        'available' => 'доступна',
                        'unavailable' => 'недоступна',
                        'unknown', null => 'неизвестно',
                        default => $state,
                    })
                    ->color(fn (?string $state): string => match ($state) {
                        'available' => 'success',
                        'unavailable' => 'danger',
                        default => 'gray',
                    })
                    ->sortable(),
                TextColumn::make('priority')
                    ->label('Приоритет')
                    ->sortable(),
                ToggleColumn::make('is_enabled')
                    ->label('Активна')
                    ->disabled(fn ($record) => $record->is_system)
                    ->sortable(),
                TextColumn::make('requests_count')
                    ->label('Запросов')
                    ->getStateUsing(fn ($record) => self::getModelStats($record->model_name, 'requests'))
                    ->numeric()
                    ->toggleable(),
                TextColumn::make('tokens_count')
                    ->label('Токенов')
                    ->getStateUsing(fn ($record) => self::getModelStats($record->model_name, 'tokens'))
                    ->numeric()
                    ->toggleable(),
                TextColumn::make('proxyModel.last_seen_at')
                    ->label('Синхронизация')
                    ->dateTime('d.m.Y H:i')
                    ->timezone(config('app.timezone'))
                    ->placeholder('-')
                    ->sortable(),
            ])
            ->recordActions([
                EditAction::make(),
                DeleteAction::make()
                    ->visible(fn ($record) => !$record->is_system),
            ])
            ->checkIfRecordIsSelectableUsing(fn ($record) => !$record->is_system)
            ->toolbarActions([
                BulkActionGroup::make([
                    DeleteBulkAction::make(),
                ]),
            ]);
    }

    /**
     * Получить агрегированную статистику модели из ai_usage_events
     */
    private static function getModelStats(string $modelName, string $type): int
    {
        static $statsCache = null;

        if ($statsCache === null) {
            $statsCache = AiUsageEvent::query()
                ->selectRaw('model, COUNT(*) as requests, SUM(total_tokens) as tokens')
                ->whereNotNull('model')
                ->groupBy('model')
                ->get()
                ->mapWithKeys(fn ($item) => [
                    $item->model => [
                        'requests' => $item->requests,
                        'tokens' => (int) $item->tokens,
                    ]
                ])
                ->all();
        }

        return match ($type) {
            'requests' => $statsCache[$modelName]['requests'] ?? 0,
            'tokens' => $statsCache[$modelName]['tokens'] ?? 0,
            default => 0,
        };
    }
}
