<?php

namespace App\Filament\Resources\LlmSettings\Schemas;

use App\Models\LlmProxyModel;
use App\Models\LlmSettings;
use Filament\Forms\Components\Select;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Toggle;
use Filament\Schemas\Schema;

class LlmSettingsForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                Select::make('model_name')
                    ->label('Модель')
                    ->options(fn (?LlmSettings $record) => self::getModelOptions($record))
                    ->searchable()
                    ->required()
                    ->helperText(fn (?LlmSettings $record) => $record?->is_system
                        ? 'Доступны только модели Yandex'
                        : 'Показаны только доступные модели из llm-proxy'
                    ),
                TextInput::make('base_url')
                    ->label('Base URL')
                    ->visible(fn (?LlmSettings $record) => $record?->is_system ?? false)
                    ->default(LlmSettings::YANDEX_BASE_URL)
                    ->helperText('URL для API Яндекс'),
                TextInput::make('priority')
                    ->label('Приоритет')
                    ->numeric()
                    ->required()
                    ->minValue(0)
                    ->default(fn () => self::getNextPriority())
                    ->helperText('Меньше значение — выше приоритет')
                    ->hidden(fn (?LlmSettings $record) => $record?->is_system ?? false),
                Toggle::make('is_enabled')
                    ->label('Активна')
                    ->default(true)
                    ->disabled(fn (?LlmSettings $record) => $record?->is_system ?? false)
                    ->hidden(fn (?LlmSettings $record) => $record?->is_system ?? false),
            ]);
    }

    private static function getModelOptions(?LlmSettings $record = null): array
    {
        if ($record?->is_system) {
            return array_combine(
                LlmSettings::YANDEX_MODELS,
                LlmSettings::YANDEX_MODELS
            );
        }

        return LlmProxyModel::query()
            ->where('status', 'available')
            ->whereNotIn('name', LlmSettings::YANDEX_MODELS)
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

    private static function getNextPriority(): int
    {
        $maxPriority = LlmSettings::query()
            ->where('provider_type', LlmSettings::PROVIDER_TYPE_PROXY)
            ->max('priority');
        return ($maxPriority ?? -1) + 1;
    }
}
