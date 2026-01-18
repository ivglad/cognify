<?php

namespace App\Filament\Resources\LlmRoutingProfiles\Schemas;

use App\Models\LlmProxyModel;
use App\Models\LlmRoutingProfile;
use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Toggle;
use Filament\Schemas\Schema;

class LlmRoutingProfileForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                Select::make('model_name')
                    ->label('Модель')
                    ->options(fn (?LlmRoutingProfile $record) => self::getModelOptions($record))
                    ->searchable()
                    ->required()
                    ->helperText(fn (?LlmRoutingProfile $record) => $record?->is_system
                        ? 'Доступны только модели Yandex'
                        : 'Показаны только доступные модели из llm-proxy'
                    ),
                TextInput::make('base_url')
                    ->label('Base URL')
                    ->visible(fn (?LlmRoutingProfile $record) => $record?->is_system ?? false)
                    ->default(LlmRoutingProfile::YANDEX_BASE_URL)
                    ->helperText('URL для API Яндекс'),
                TextInput::make('priority')
                    ->label('Приоритет')
                    ->numeric()
                    ->required()
                    ->minValue(0)
                    ->default(fn () => self::getNextPriority())
                    ->helperText('Меньше значение — выше приоритет')
                    ->hidden(fn (?LlmRoutingProfile $record) => $record?->is_system ?? false),
                Toggle::make('is_enabled')
                    ->label('Активна')
                    ->default(true)
                    ->disabled(fn (?LlmRoutingProfile $record) => $record?->is_system ?? false)
                    ->hidden(fn (?LlmRoutingProfile $record) => $record?->is_system ?? false),
            ]);
    }

    /**
     * Получить список доступных моделей для выпадающего списка
     */
    private static function getModelOptions(?LlmRoutingProfile $record = null): array
    {
        if ($record?->is_system) {
            return array_combine(
                LlmRoutingProfile::YANDEX_MODELS,
                LlmRoutingProfile::YANDEX_MODELS
            );
        }

        return LlmProxyModel::query()
            ->where('status', 'available')
            ->whereNotIn('name', LlmRoutingProfile::YANDEX_MODELS)
            ->orderBy('name')
            ->get(['name', 'metadata'])
            ->mapWithKeys(fn (LlmProxyModel $model): array => [
                $model->name => sprintf(
                    '%s (%s)',
                    $model->name,
                    data_get($model->metadata, 'owned_by', '-')
                ),
            ])
            ->all();
    }

    /**
     * Получить следующий приоритет (максимальный + 1)
     */
    private static function getNextPriority(): int
    {
        $maxPriority = LlmRoutingProfile::query()
            ->where('provider_type', LlmRoutingProfile::PROVIDER_TYPE_PROXY)
            ->max('priority');
        return ($maxPriority ?? -1) + 1;
    }
}
